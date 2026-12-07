from sabueso._private.argdigest._shared import refuse


def digest_uniprot_input(uniprot_input, caller=None):
    from sabueso.tools.db.uniprot import UniProtResult

    if isinstance(uniprot_input, (str, UniProtResult)):
        return uniprot_input
    raise refuse(
        "uniprot_input",
        uniprot_input,
        caller,
        "expected an accession or captured UniProtKB entry",
    )
