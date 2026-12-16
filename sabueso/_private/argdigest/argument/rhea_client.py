from sabueso._private.argdigest._shared import client


def digest_rhea_client(rhea_client, caller=None):
    return client("rhea_client", rhea_client, caller)
