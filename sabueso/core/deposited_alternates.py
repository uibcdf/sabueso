"""Verify the active deposited observation on each MolSysMT atom-site axis."""

UNLABELLED = {"", ".", "?"}
SITE_FIELDS = (
    "pdbx_PDB_model_num",
    "label_entity_id",
    "label_asym_id",
    "label_seq_id",
    "label_comp_id",
    "label_atom_id",
    "auth_asym_id",
    "auth_seq_id",
    "auth_comp_id",
    "pdbx_PDB_ins_code",
)


def _sites(msm, system):
    locations = msm.get(system, element="atom", alternate_location=True)
    if locations is None:
        return {}
    if len(locations) != 1 or not isinstance(locations[0], dict):
        raise ValueError("Expected one native alternate-location site map.")
    return locations[0]


def _observations(site):
    from pyunitwizard import get_value

    positions = get_value(site["coordinates"], to_unit="angstrom")
    observations = {}
    for atom_id, label, occupancy, position in zip(
        site["atom_id"], site["location_id"], site["occupancy"], positions, strict=True
    ):
        atom_id = str(atom_id)
        if atom_id in observations:
            raise ValueError("An observation ID must occur once at a site.")
        observations[atom_id] = (str(label), occupancy, position)
    return observations


def _same_observations(actual, deposited):
    from numpy import array_equal

    return actual.keys() == deposited.keys() and all(
        label == deposited[key][0]
        and array_equal(occupancy, deposited[key][1], equal_nan=True)
        and array_equal(position, deposited[key][2])
        for key, (label, occupancy, position) in actual.items()
    )


def _site_key(row):
    return tuple(row.get(field) for field in SITE_FIELDS)


def check_active_observations(msm, system, original, active, default, by_id):
    """Return an exact-site diagnostic, or None for a verified projection."""
    from numpy import array_equal, isfinite
    from pyunitwizard import get_value

    try:
        expected_sites = _sites(msm, original)
        actual_sites = _sites(msm, system)
        if actual_sites.keys() - expected_sites.keys():
            return "coordinate_alternate_site_mismatch"
        expected_positions = get_value(
            msm.get(original, coordinates=True), to_unit="angstrom"
        ).copy()
        seen = set()
        seen_sites = set()
        for index, (active_id, default_id) in enumerate(
            zip(active, default, strict=True)
        ):
            if index not in expected_sites:
                if (
                    active_id != default_id
                    or default_id not in by_id
                    or by_id[default_id]["label_alt_id"] not in UNLABELLED
                ):
                    return "coordinate_alternate_site_mismatch"
                observations = {default_id}
                site_key = _site_key(by_id[default_id])
            else:
                projected = _observations(expected_sites[index])
                if (
                    default_id not in projected
                    or active_id not in projected
                    or projected.keys() - by_id.keys()
                ):
                    return "coordinate_alternate_site_mismatch"
                labels = set()
                site_keys = set()
                for atom_id, (label, _, _) in projected.items():
                    row = by_id[atom_id]
                    if label in UNLABELLED or label != row["label_alt_id"]:
                        return "coordinate_alternate_site_mismatch"
                    labels.add(label)
                    site_keys.add(_site_key(row))
                if len(labels) != len(projected) or len(site_keys) != 1:
                    return "coordinate_alternate_site_mismatch"
                (site_key,) = site_keys
                if index in actual_sites and not _same_observations(
                    _observations(actual_sites[index]), projected
                ):
                    return "coordinate_alternate_observation_mismatch"
                observations = projected.keys()
                expected_positions[0, index] = projected[active_id][2]
            if seen.intersection(observations) or site_key in seen_sites:
                return "coordinate_alternate_site_mismatch"
            seen.update(observations)
            seen_sites.add(site_key)
        if seen != by_id.keys() or expected_sites.keys() - set(range(len(default))):
            return "coordinate_alternate_site_mismatch"
        actual = get_value(msm.get(system, coordinates=True), to_unit="angstrom")
        if not isfinite(actual).all() or not array_equal(actual, expected_positions):
            return "coordinate_positions_mismatch"
    except (KeyError, ValueError, TypeError, IndexError):
        return "coordinate_alternate_site_mismatch"
    return None
