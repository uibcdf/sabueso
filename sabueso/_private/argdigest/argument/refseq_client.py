from sabueso._private.argdigest._shared import client


def digest_refseq_client(refseq_client, caller=None):
    return client("refseq_client", refseq_client, caller)
