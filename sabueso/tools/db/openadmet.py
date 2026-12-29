"""Original OpenADMET ExpansionRx rows and their independently cited measurements."""

from smonitor import signal

from sabueso._private.argdigest import arg_digest
from sabueso.core.source_acquisition import acquisition, capture_acquisitions
from sabueso.mappings import openadmet as table

from . import _compound_release as release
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


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_microsomal_clearance(
    compound_id, client=None, *, assay_species=None, skip_digestion=False
):
    """Read liver microsomal CLint by exact ID for human, rat, mouse or all three."""
    from sabueso._private.argdigest.argument.assay_species import digest_assay_species

    species = digest_assay_species(assay_species)
    return release.by_id(
        table,
        get_records(client=client),
        compound_id,
        key=table.CLEARANCE,
        selection=species,
    )


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_caco2_permeability(compound_id, client=None, skip_digestion=False):
    """Read A to B apparent permeability in cm/s for an exact ExpansionRx ID."""
    return release.by_id(
        table, get_records(client=client), compound_id, key="caco2_permeability"
    )


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_caco2_efflux_ratio(compound_id, client=None, skip_digestion=False):
    """Read the independently reported Caco-2 efflux ratio."""
    return release.by_id(
        table, get_records(client=client), compound_id, key="caco2_efflux_ratio"
    )


@signal(tags=["api", "source"])
@arg_digest()
@capture_acquisitions
def get_fraction_unbound(compound_id, client=None, skip_digestion=False):
    """Read percentages unbound in mouse plasma, brain and gastrocnemius muscle."""
    return release.by_id(
        table, get_records(client=client), compound_id, key="fraction_unbound"
    )
