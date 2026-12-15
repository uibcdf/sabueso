from sabueso._private.argdigest._shared import client


def digest_sabio_rk_client(sabio_rk_client, caller=None):
    return client("sabio_rk_client", sabio_rk_client, caller)
