from sabueso._private.argdigest._shared import refuse


def digest_eppic_sequences(eppic_sequences, caller=None):
    if (
        isinstance(eppic_sequences, dict)
        and eppic_sequences.get("source") == "EPPIC"
        and eppic_sequences.get("kind") == "sequences"
    ):
        return eppic_sequences
    raise refuse(
        "eppic_sequences",
        eppic_sequences,
        caller,
        "expected the response from eppic.get_sequences",
    )
