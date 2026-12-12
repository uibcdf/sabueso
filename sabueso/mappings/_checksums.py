"""Checksum algorithms used in native record validation."""


def crc64(sequence):
    """CRC-64/ISO: reflected 0xD800000000000000, initial/final zero."""
    value = 0
    for byte in sequence.encode("ascii"):
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xD800000000000000 if value & 1 else 0)
    return f"{value:016X}"
