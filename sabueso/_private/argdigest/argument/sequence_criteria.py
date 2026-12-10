from numbers import Real

from sabueso._private.argdigest._shared import refuse
from sabueso.core.card_sequence_match import CRITERIA


def digest_sequence_criteria(sequence_criteria, caller=None):
    if sequence_criteria is None:
        return dict(CRITERIA)
    if (
        isinstance(sequence_criteria, dict)
        and sequence_criteria.keys() <= CRITERIA.keys()
        and all(
            not isinstance(value, bool) and isinstance(value, Real) and 0 <= value <= 1
            for value in sequence_criteria.values()
        )
    ):
        return {
            **CRITERIA,
            **{key: float(value) for key, value in sequence_criteria.items()},
        }
    raise refuse(
        "sequence_criteria",
        sequence_criteria,
        caller,
        "expected named identity and coverage fractions between zero and one",
    )
