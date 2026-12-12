from sabueso._private.argdigest._shared import refuse


def digest_fasta(fasta, caller=None):
    if isinstance(fasta, (str, bytes)) and fasta:
        return fasta
    raise refuse("fasta", None, caller, "expected FASTA text or bytes")
