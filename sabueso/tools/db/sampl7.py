"""SAMPL7 intrinsic solubility and chemical stability with native records."""

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.mappings import sampl7 as table

from . import _compound_release as release
from ._record import online

BASE = "https://raw.githubusercontent.com/samplchallenges/SAMPL7/1.1/physical_property/"
FILES = {
    table.FILENAME: (BASE + "experimental_data/" + table.FILENAME, 2100, table.SHA256),
    table.IDS: (
        BASE + "experimental_data/" + table.IDS,
        241,
        "519195d86dd4024f8faf6a0e8fe2275c719cf147c7bcf984b923384b3fd24a49",
    ),
    table.STRUCTURES: (
        BASE + "logP/" + table.STRUCTURES,
        1137,
        "69b568a074fdd6be32e4bc17760e95bedad24610ae9816743a6ee8e82ef4b840",
    ),
}


class OnlineSAMPL7Client(release.OnlineRelease):
    """Retrieve the verified public files. Card reads also check PubChem."""

    @acquisition(table.SOURCE, "release", summarize=release.summary(table))
    def fetch_release(self):
        return self._fetch(table, FILES)


class SnapshotSAMPL7Client(release.SnapshotRelease):
    """Read the original files in a directory. Supply pubchem_client for Cards."""

    @acquisition(
        table.SOURCE, "release", fixture=True, summarize=release.summary(table)
    )
    def fetch_release(self):
        return self._fetch(FILES)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_records(client=None, skip_digestion=False):
    """Read all native SAMPL7 rows in source order without querying PubChem."""
    return release.records(online(client, OnlineSAMPL7Client), table, FILES)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_intrinsic_solubility(compound_id, client=None, skip_digestion=False):
    """Read one source compound by its exact SAMPL7 ID, e.g. SM26."""
    return release.by_id(table, get_records(client=client), compound_id)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_chemical_stability(compound_id, client=None, skip_digestion=False):
    """Read percent remaining in aqueous buffer and the published exposure conditions."""
    return release.by_id(
        table, get_records(client=client), compound_id, key=table.STABILITY
    )
