from sabueso._private.argdigest._shared import client


def digest_q_biolip_client(q_biolip_client, caller=None):
    return client("q_biolip_client", q_biolip_client, caller)
