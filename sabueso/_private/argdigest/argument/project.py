import re

from sabueso._private.argdigest._shared import refuse


def digest_project(project, caller=None):
    if isinstance(project, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,99}", project):
        return project
    raise refuse(
        "project", project, caller, "expected one exact BioMart genome selector"
    )
