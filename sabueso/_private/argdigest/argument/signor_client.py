from sabueso._private.argdigest._shared import client


def digest_signor_client(signor_client, caller=None):
    return client("signor_client", signor_client, caller)
