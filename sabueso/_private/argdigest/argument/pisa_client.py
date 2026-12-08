from sabueso._private.argdigest._shared import client


def digest_pisa_client(pisa_client, caller=None):
    return client("pisa_client", pisa_client, caller)
