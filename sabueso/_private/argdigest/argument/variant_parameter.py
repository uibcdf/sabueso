from .reference_parameter import _parameter


def digest_variant_parameter(variant_parameter, caller=None):
    return _parameter(variant_parameter, "variant_parameter", caller)
