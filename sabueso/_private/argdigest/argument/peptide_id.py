from sabueso._private.argdigest._shared import refuse


def digest_peptide_id(peptide_id, caller=None):
    if (
        isinstance(peptide_id, str)
        and peptide_id
        and peptide_id.isprintable()
        and not any(c.isspace() or c == ">" for c in peptide_id)
    ):
        return peptide_id
    raise refuse(
        "peptide_id",
        peptide_id,
        caller,
        "expected one exact protein FASTA header token",
    )
