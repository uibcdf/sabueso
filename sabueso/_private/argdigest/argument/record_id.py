from sabueso._private.argdigest._shared import refuse


def digest_record_id(record_id, caller=None):
    if (
        isinstance(record_id, str)
        and record_id
        and record_id.isprintable()
        and not any(c.isspace() or c == ">" for c in record_id)
    ):
        return record_id
    raise refuse(
        "record_id", record_id, caller, "expected one exact FASTA header token"
    )
