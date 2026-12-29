"""OpenADMET kinetic solubility with the complete original records."""

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.mappings import openadmet as table

from . import _solubility_release as release
from ._record import online

FILES = {
    table.FILENAME: (
        f"https://zenodo.org/records/21504733/files/{table.FILENAME}?download=1",
        686791,
        table.SHA256,
    )
}


class OnlineOpenADMETClient(release.OnlineRelease):
    """Retrieve the verified public files. Card reads also check PubChem."""

    @acquisition(table.SOURCE, "release", summarize=release.summary(table))
    def fetch_release(self):
        return self._fetch(table, FILES)


class SnapshotOpenADMETClient(release.SnapshotRelease):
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
    """Read all native OpenADMET rows in source order without querying PubChem."""
    return release.records(online(client, OnlineOpenADMETClient), table, FILES)


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_kinetic_solubility(compound_id, client=None, skip_digestion=False):
    """Read one source compound by its exact OpenADMET ID, e.g. E-0010600."""
    return release.by_id(table, get_records(client=client), compound_id)
