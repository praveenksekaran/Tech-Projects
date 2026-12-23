"""Deploy an image to an ECS service, wait for stability, roll back on failure.

Usage:
  python scripts/deploy_ecs.py --cluster orders-dev --service orders-api \
      --container app --image 123456789012.dkr.ecr.ap-south-1.amazonaws.com/orders-api:ab12cd34

Exit codes: 0 deployed, 1 deployment failed (rollback attempted), 2 bad input/state.
"""

from __future__ import annotations

import argparse
import sys

import boto3
from botocore.exceptions import WaiterError

# Fields accepted by RegisterTaskDefinition. describe_task_definition also returns
# read-only fields (revision, status, taskDefinitionArn, ...) that must be dropped.
REGISTERABLE = {
    "family",
    "taskRoleArn",
    "executionRoleArn",
    "networkMode",
    "containerDefinitions",
    "volumes",
    "placementConstraints",
    "requiresCompatibilities",
    "cpu",
    "memory",
    "pidMode",
    "ipcMode",
    "proxyConfiguration",
    "inferenceAccelerators",
    "ephemeralStorage",
    "runtimePlatform",
}


def new_task_definition(ecs, current_arn: str, container: str, image: str) -> dict:
    """Copy the current task definition, swapping only the container image."""
    resp = ecs.describe_task_definition(taskDefinition=current_arn, include=["TAGS"])
    spec = {k: v for k, v in resp["taskDefinition"].items() if k in REGISTERABLE}
    if resp.get("tags"):
        spec["tags"] = resp["tags"]
    for c in spec["containerDefinitions"]:
        if c["name"] == container:
            c["image"] = image
            break
    else:
        names = [c["name"] for c in spec["containerDefinitions"]]
        raise SystemExit(f"container '{container}' not in task definition (found: {names})")
    return spec


def wait_stable(ecs, cluster: str, service: str, timeout: int) -> None:
    delay = 15
    ecs.get_waiter("services_stable").wait(
        cluster=cluster,
        services=[service],
        WaiterConfig={"Delay": delay, "MaxAttempts": max(1, timeout // delay)},
    )


def current_task_definition(ecs, cluster: str, service: str) -> str:
    return ecs.describe_services(cluster=cluster, services=[service])["services"][0]["taskDefinition"]


def roll_back(ecs, cluster: str, service: str, previous_arn: str, timeout: int) -> None:
    if current_task_definition(ecs, cluster, service) == previous_arn:
        print("service already on the previous revision (ECS circuit breaker rolled back)")
        return
    print(f"rolling back to {previous_arn}")
    ecs.update_service(cluster=cluster, service=service, taskDefinition=previous_arn, forceNewDeployment=True)
    try:
        wait_stable(ecs, cluster, service, timeout)
        print("rollback complete")
    except WaiterError as exc:
        print(f"ROLLBACK DID NOT STABILISE: {exc}. Page the on-call engineer.", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--cluster", required=True)
    p.add_argument("--service", required=True)
    p.add_argument("--container", default="app")
    p.add_argument("--image", required=True)
    p.add_argument("--region", default=None)
    p.add_argument("--timeout", type=int, default=600, help="seconds to wait for stability")
    a = p.parse_args(argv)

    ecs = boto3.client("ecs", region_name=a.region)
    services = ecs.describe_services(cluster=a.cluster, services=[a.service])["services"]
    if not services or services[0]["status"] != "ACTIVE":
        print(f"service {a.service} not found or not ACTIVE in cluster {a.cluster}", file=sys.stderr)
        return 2
    previous = services[0]["taskDefinition"]

    spec = new_task_definition(ecs, previous, a.container, a.image)
    new_arn = ecs.register_task_definition(**spec)["taskDefinition"]["taskDefinitionArn"]
    print(f"previous revision: {previous}\nnew revision:      {new_arn}\nimage:             {a.image}")

    ecs.update_service(cluster=a.cluster, service=a.service, taskDefinition=new_arn, forceNewDeployment=True)
    try:
        wait_stable(ecs, a.cluster, a.service, a.timeout)
        running = current_task_definition(ecs, a.cluster, a.service)
        if running != new_arn:
            raise RuntimeError(f"service is on {running}: ECS rolled the deployment back")
    except (WaiterError, RuntimeError) as exc:
        print(f"DEPLOY FAILED: {exc}", file=sys.stderr)
        roll_back(ecs, a.cluster, a.service, previous, a.timeout)
        return 1

    print("deploy OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())