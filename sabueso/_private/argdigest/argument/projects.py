from sabueso._private.argdigest._shared import refuse
from sabueso._private.argdigest.argument.project import digest_project


def digest_projects(projects, caller=None):
    if isinstance(projects, (tuple, list)) and projects:
        values = [digest_project(item, caller) for item in projects]
        if len(set(values)) == len(values):
            return values
    raise refuse(
        "projects",
        projects,
        caller,
        "expected a nonempty ordered list of distinct BioMart genome selectors",
    )
