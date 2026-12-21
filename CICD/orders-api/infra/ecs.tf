terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

variable "env" { type = string }
variable "region" { type = string }
variable "ecr_repository_url" { type = string }

variable "bootstrap_image_tag" {
  type        = string
  description = "Any existing tag, used only to create the first task definition"
}

variable "private_subnet_ids" { type = list(string) }
variable "service_security_group_id" { type = string }
variable "target_group_arn" { type = string }

variable "container_port" {
  type    = number
  default = 8000
}

variable "desired_count" {
  type    = number
  default = 2
}

variable "cpu" {
  type    = number
  default = 256
}

variable "memory" {
  type    = number
  default = 512
}

variable "github_repository" {
  type        = string
  description = "e.g. my-org/orders-api"
}

variable "github_subjects" {
  type        = list(string)
  description = "OIDC sub claims allowed to assume the role, e.g. [\"repo:my-org/orders-api:environment:dev\"]"
}

variable "github_oidc_provider_arn" { type = string }

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/orders-api-${var.env}"
  retention_in_days = 30
}

resource "aws_ecs_cluster" "this" {
  name = "orders-${var.env}"

  setting {
    name  = "containerInsights"
    value = "enabled"
  }
}

data "aws_iam_policy_document" "ecs_tasks_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "orders-${var.env}-exec"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume.json
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

# Application permissions: start empty, add only what the code needs.
resource "aws_iam_role" "task" {
  name               = "orders-${var.env}-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume.json
}

resource "aws_ecs_task_definition" "app" {
  family                   = "orders-${var.env}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name         = "app"
      image        = "${var.ecr_repository_url}:${var.bootstrap_image_tag}"
      essential    = true
      portMappings = [{ containerPort = var.container_port, protocol = "tcp" }]
      environment  = [{ name = "APP_ENV", value = var.env }]
      # Secrets come from Secrets Manager / SSM at task start (execution role needs read access):
      # secrets = [{ name = "DB_PASSWORD", valueFrom = "arn:aws:secretsmanager:...:secret:orders/${var.env}/db" }]
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.app.name
          awslogs-region        = var.region
          awslogs-stream-prefix = "app"
        }
      }
    }
  ])
}

resource "aws_ecs_service" "app" {
  name            = "orders-api"
  cluster         = aws_ecs_cluster.this.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  deployment_minimum_healthy_percent = 100
  deployment_maximum_percent         = 200
  health_check_grace_period_seconds  = 30

  # ECS stops a deployment whose new tasks keep failing and rolls back automatically.
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  network_configuration {
    subnets          = var.private_subnet_ids
    security_groups  = [var.service_security_group_id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = var.target_group_arn
    container_name   = "app"
    container_port   = var.container_port
  }

  # The PIPELINE owns the task definition (a new revision per deploy); autoscaling owns the count.
  # Without this, `terraform apply` would revert the running version.
  lifecycle {
    ignore_changes = [task_definition, desired_count]
  }
}