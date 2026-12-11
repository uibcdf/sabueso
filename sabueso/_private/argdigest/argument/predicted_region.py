from sabueso._private.argdigest.argument.region import digest_region


def digest_predicted_region(predicted_region, caller=None):
    return digest_region(predicted_region, caller=caller)
