from sabueso._private.argdigest._shared import client


def digest_road_client(road_client, caller=None):
    return client("road_client", road_client, caller)
