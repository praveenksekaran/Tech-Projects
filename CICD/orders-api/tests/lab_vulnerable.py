import hashlib
import subprocess

import yaml

def secrects_manager() -> str:
    ...

#PASSWORD = "admin123"                                   # B105 hardcoded password
PASSWORD = secrects_manager()


def run(cmd: str):
#    return subprocess.call(cmd, shell=True)             # B602 shell=True with user input
    return subprocess.run(cmd,shell=False)


def load(text: str):
#    return yaml.load(text)                              # B506 unsafe yaml.load
    return yaml.safe_load(text)

def fingerprint(data: str) -> str:
#    return hashlib.md5(data.encode()).hexdigest()       # B324 weak hash
    return hashlib.sha256(data.encode()).hexdigest() 
