import re

from sabueso._private.argdigest._shared import refuse


def digest_assembly_id(assembly_id, caller=None):
    from sabueso.core.tile import ASSEMBLY_ID

    if isinstance(assembly_id, str) and re.fullmatch(ASSEMBLY_ID, assembly_id):
        return assembly_id
    raise refuse(
        "assembly_id", assembly_id, caller, "expected a native assembly identifier"
    )
