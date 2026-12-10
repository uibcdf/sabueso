"""Sequence comparison counts shared by the Card and Deck readers."""


def measurements(query, reference, aligned_query, aligned_reference):
    pairs = [
        (a, b)
        for a, b in zip(aligned_query, aligned_reference, strict=True)
        if "-" not in (a, b)
    ]
    identical = sum(a == b for a, b in pairs)
    return {
        "matches": identical,
        "query_length": len(query),
        "reference_length": len(reference),
        "paired": len(pairs),
        "substitutions": len(pairs) - identical,
        "query_coverage": len(pairs) / len(query),
        "reference_coverage": len(pairs) / len(reference),
        "aligned_query": aligned_query,
        "aligned_reference": aligned_reference,
    }
