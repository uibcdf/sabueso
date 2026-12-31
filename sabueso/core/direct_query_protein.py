"""Protein candidates and focused property reads from retained source records."""

from dataclasses import replace
from functools import cache

from sabueso.tools.db import pdbe_kb, uniprot
from sabueso.tools.db._record import source_record
from sabueso.tools.deck.entity_inventory import _alignment_candidates, _CapturedRCSB
from sabueso.tools.sequence import find_protein_candidates

from .effect_properties import REPORTS
from .errors import ConnectorError, NotArchivedError, OfflineError, RecordNotFoundError
from .molecular_properties import PROPERTIES, PropertyAnswer
from .molecular_query_native import primary_accession

DEPOSIT_PROPERTIES = {
    "biological_assemblies": "explicit_pdb_assembly_context_required",
    "deposited_ligand_measurements": "explicit_pdb_entry_context_required",
}


def source_failure(error):
    if isinstance(error, (NotArchivedError, OfflineError)):
        status = "not_queried"
    elif isinstance(error, RecordNotFoundError):
        records = getattr(error, "acquisition_trace", {}).get("records", [])
        status = (
            "unavailable"
            if any(row.get("outcome") == "unavailable" for row in records)
            else "not_stated"
        )
    else:
        status = "unavailable"
    return PropertyAnswer(status=status, reason=str(error))


def read_source(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except (ConnectorError, RecordNotFoundError) as exc:
        return source_failure(exc)


def _entry_matches(envelope, accession):
    row = envelope["record"]
    return row.get("primaryAccession") == accession and row.get("entryType") in {
        "UniProtKB reviewed (Swiss-Prot)",
        "UniProtKB unreviewed (TrEMBL)",
    }


def _names(row):
    description = row.get("proteinDescription") or {}
    for name in (
        description.get("recommendedName") or {},
        *(description.get("alternativeNames") or []),
        *(description.get("submissionNames") or []),
    ):
        for field in (name.get("fullName") or {}, *(name.get("shortNames") or [])):
            text = field.get("value")
            if isinstance(text, str) and text.strip():
                yield " ".join(text.casefold().split())


def _check_hints(envelope, hints):
    row = envelope["record"]
    if "taxon_id" in hints:
        taxon = (row.get("organism") or {}).get("taxonId")
        if type(taxon) is not int or taxon < 1:
            return "source_taxon_unverified"
        if taxon != hints["taxon_id"]:
            return "source_taxon_differs"
    if "name" in hints:
        names = tuple(_names(row))
        if not names:
            return "source_name_unverified"
        if hints["name"].casefold() not in names:
            return "source_name_differs"
    return None


class _Entries:
    """Share individual UniProt reads, including failures, across all routes."""

    def __init__(self, client):
        self.client = client or uniprot.OnlineUniProtClient()
        self._fetch = cache(self._fetch_once)

    def _fetch_once(self, accession):
        try:
            return self.client.fetch_entry(accession)
        except (ConnectorError, RecordNotFoundError) as exc:
            return exc

    def fetch_entry(self, accession):
        result = self._fetch(accession)
        if isinstance(result, Exception):
            raise result
        return result


class ProteinLookup:
    def __init__(
        self,
        msm,
        hints,
        uniprot_client,
        uniparc_client,
        reference_sequences,
        pdbe_kb_client=None,
        brenda_client=None,
        road_client=None,
        q_biolip_client=None,
        sabio_rk_client=None,
        rhea_client=None,
        *,
        keys=(),
        ligand_deck=None,
        ligand=None,
        store=None,
        chembl_client=None,
        bindingdb_client=None,
        skempi_client=None,
        signor_client=None,
        unichem_client=None,
    ):
        self.msm = msm
        self.hints = hints
        self.entries = _Entries(uniprot_client)
        self.uniparc_client = uniparc_client
        self.pdbe_kb_client = pdbe_kb_client
        self.brenda_client = brenda_client
        self.road_client = road_client
        self.q_biolip_client = q_biolip_client
        self.sabio_rk_client = sabio_rk_client
        self.rhea_client = rhea_client
        self.references = reference_sequences or {}
        self._entry = cache(self._read_entry)
        self.exact = cache(self._exact)
        self.clues = cache(self._clues)
        self._cards = {}
        self._values = {}
        self._interface_cards = {}
        self._effect_card = cache(self._capture_effects)
        self._store = store
        self.profile_card = cache(self._profile_card)
        self._effects = cache(self._effect_answers)
        self.skempi_client = skempi_client
        self.signor_client = signor_client
        self._effect_keys = set(keys).intersection(
            REPORTS
            | {
                "kinetic_participants",
                "interface_mutations",
                "reaction_participants",
                "regulatory_relations",
                "activity_regulators",
            }
        )
        if self._effect_keys:
            self._effect_keys.update(
                set(keys)
                & {
                    "enzyme_kinetics",
                    "enzyme_modulators",
                    "road_sites",
                    "q_biolip_sites",
                }
            )
        self._ligand_deck = ligand_deck
        self._ligand = ligand
        self._assay_clients = dict(
            chembl_client=chembl_client,
            bindingdb_client=bindingdb_client,
            unichem_client=unichem_client,
        )

    def _read_entry(self, accession):
        try:
            return uniprot.get_entry(accession, client=self.entries)
        except (ConnectorError, RecordNotFoundError) as exc:
            return exc

    def entry(self, accession, *, required=False):
        result = self._entry(accession)
        if isinstance(result, Exception):
            if required:
                raise result
            return source_failure(result)
        if _entry_matches(result, accession):
            return result
        if required:
            raise ConnectorError(
                f"UniProt {accession} did not supply a verified primary record."
            )
        return PropertyAnswer(
            status="unassigned", reason="primary_accession_unverified"
        )

    def card_for(self, accession):
        """Use the same verified entry as the requested positional properties."""
        answer = self.assigned("canonical_sequence", accession)
        return self._cards.get(accession) if answer.status == "known" else None

    def property(self, key, envelope, *, acquire_linked=False, structure_ref=None):
        if isinstance(envelope, PropertyAnswer):
            return envelope
        accession = envelope["record"]["primaryAccession"]
        if key in self._effect_keys:
            if not acquire_linked:
                return PropertyAnswer(
                    status="not_queried", reason=f"candidate_{key}_not_queried"
                )
            return self._effects(accession)[key]
        if key in (
            "enzyme_modulators",
            "road_sites",
            "q_biolip_sites",
            "enzyme_kinetics",
        ):
            if not acquire_linked:
                return PropertyAnswer(
                    status="not_queried",
                    reason="candidate_modulators_not_queried"
                    if key == "enzyme_modulators"
                    else f"candidate_{key}_not_queried",
                )
            if (accession, key) not in self._values:
                self._values[accession, key] = self._linked_annotation(
                    key, accession, envelope
                )
            return self._values[accession, key]
        if accession not in self._cards:
            self._cards[accession] = uniprot.create_protein_card_from_json(
                envelope["record"], envelope["retrieved_at"]
            )
        if key in DEPOSIT_PROPERTIES:
            return PropertyAnswer(status="not_queried", reason=DEPOSIT_PROPERTIES[key])
        if key == "interfaces":
            if not acquire_linked:
                return PropertyAnswer(
                    status="not_queried",
                    reason="candidate_interface_source_not_queried",
                )
            return self._interfaces(accession, structure_ref)
        if (accession, key) not in self._values:
            card = self._cards[accession]
            self._values[accession, key] = PROPERTIES[key].reader(
                card, card.pinned_ref(), cite=True
            )
        return self._values[accession, key]

    def _capture_effects(self, accession):
        """Build one explicitly scoped capture after an exact accession is admitted."""
        from sabueso.resolver import EntityResolver
        from sabueso.tools.resolve import resolve

        from .card_enrichment import CONCEPTS, PROVIDERS

        keys = self._effect_keys
        options = {}
        for name in sorted({name for key in keys for name in CONCEPTS[key]}):
            if name == "chembl":
                options.update(
                    chembl={}, chembl_client=self._assay_clients["chembl_client"]
                )
            elif name == "bindingdb":
                options.update(bindingdb={}, **self._assay_clients)
            else:
                client = PROVIDERS[name].client_argument
                options.update({name: True, client: getattr(self, client)})
        try:
            card, _ = resolve(
                "uniprot:" + accession, resolver=EntityResolver(self.entries), **options
            )
        except (ConnectorError, RecordNotFoundError) as exc:
            return source_failure(exc)
        if card is None or card.id != "sabueso:protein:uniprot:" + accession:
            return PropertyAnswer(
                status="unassigned", reason="primary_accession_unverified"
            )
        return card

    def _profile_card(self, accession, tile):
        """Reuse the validated entry for this protein without a second retrieval."""
        card = self._effect_card(accession)
        if isinstance(card, PropertyAnswer):
            return card
        graph = tile.source_entry().sources[0]
        return card.enrich(
            structures=[graph["query"]["pdb_id"]], rcsb_client=_CapturedRCSB(graph)
        )

    def _effect_answers(self, accession, tile=None):
        keys = self._effect_keys
        card = self._effect_card(accession)
        if isinstance(card, PropertyAnswer):
            return dict.fromkeys(keys, card)
        answers = {}
        if tile is not None and "ligand_profiles" in keys:
            # Other columns keep their own acquisition and placement scopes.
            profile = self.profile_card(accession, tile)
            answers["ligand_profiles"] = profile.get(
                ligand_profiles=True,
                output="both",
                ligand_deck=self._ligand_deck,
                ligand=self._ligand,
            )
            if self._store is not None:
                self._store.save(profile)
            keys = keys - answers.keys()
            if not keys:
                return answers
        answer = card.get(
            **dict.fromkeys(keys, True),
            output="both",
            ligand_deck=self._ligand_deck if keys & REPORTS else None,
            ligand=self._ligand,
        )
        answers.update({next(iter(keys)): answer} if len(keys) == 1 else answer)
        if self._store is not None:
            self._store.save(card)
        return answers

    def _linked_annotation(self, key, accession, envelope):
        from sabueso.mappings.uniprot import map_protein

        from .aggregator import build_card_from_mapping
        from .merge import merge_mapping_results

        if key == "enzyme_kinetics":
            from sabueso.enrichers.sabio_rk import kinetics_mapping as project
            from sabueso.tools.db.sabio_rk import get_kinetics as fetch

            client = self.sabio_rk_client
        elif key == "q_biolip_sites":
            from sabueso.enrichers.q_biolip import site_mapping as project
            from sabueso.tools.db.q_biolip import get_sites as fetch

            client = self.q_biolip_client
        elif key == "road_sites":
            from sabueso.enrichers.road import site_mapping as project
            from sabueso.tools.db.road import get_sites as fetch

            client = self.road_client
        else:
            from sabueso.enrichers.brenda import modulator_mapping as project
            from sabueso.tools.db.brenda import get_modulators as fetch

            client = self.brenda_client
        response = read_source(fetch, accession, client=client)
        if isinstance(response, PropertyAnswer):
            return response
        mapping, outcome = project(response)
        protein = map_protein(envelope["record"], envelope["retrieved_at"])
        card = build_card_from_mapping(
            merge_mapping_results([protein, mapping]),
            meta={"entity_type": "protein"},
            entity_subjects={f"uniprot:{accession}"},
        )
        card.quality["enrichments"] = [
            {"source": response["source"], "identifier": accession, **outcome}
        ]
        return PROPERTIES[key].reader(card, card.pinned_ref(), cite=True)

    def _interfaces(self, accession, structure_ref):
        from sabueso.mappings.pdbe_kb import map_interfaces

        if accession not in self._interface_cards:
            response = read_source(
                pdbe_kb.get_interface_residues, accession, client=self.pdbe_kb_client
            )
            if isinstance(response, PropertyAnswer):
                self._interface_cards[accession] = response
            else:
                mapped = map_interfaces(
                    {
                        "accession": accession,
                        "record": response["record"],
                    },
                    response["retrieved_at"],
                )
                original = self._cards[accession]
                card = type(original).from_dict(original.to_dict())
                for assertion in mapped["source_assertions"]:
                    card.source_assertion_store.add(assertion)
                for relationship in mapped["relationships"]:
                    card.relationship_store.add(relationship)
                self._interface_cards[accession] = (
                    card
                    if mapped["relationships"]
                    else PropertyAnswer(
                        [],
                        status="not_stated",
                        coverage=[{"source": "PDBe-KB", "count": 0}],
                    )
                )
        card = self._interface_cards[accession]
        if isinstance(card, PropertyAnswer):
            return card
        return PROPERTIES["interfaces"].reader(
            card, card.pinned_ref(), cite=True, structure_ref=structure_ref
        )

    def assigned(self, key, accession, *, structure_ref=None, entry_tile=None):
        envelope = self.entry(accession)
        if not isinstance(envelope, PropertyAnswer):
            reason = _check_hints(envelope, self.hints)
            if reason:
                return PropertyAnswer(status="unassigned", reason=reason)
            if (
                entry_tile is not None
                and key in self._effect_keys
                and "ligand_profiles" in self._effect_keys
            ):
                return self._effects(accession, entry_tile)[key]
        return self.property(
            key, envelope, acquire_linked=True, structure_ref=structure_ref
        )

    def _clues(self):
        result = read_source(
            uniprot.explore_search,
            self.hints["name"],
            self.hints["taxon_id"],
            client=self.entries.client,
        )
        if isinstance(result, PropertyAnswer):
            return result, [], {}
        source = result.original
        coverage = {**result.coverage}
        checks = []
        exact = []
        seen = set()
        for i, row in enumerate(source["record"]["results"]):
            accession = primary_accession(row.get("primaryAccession"))
            if accession in seen or accession is None:
                coverage["status"] = "partial"
                continue
            seen.add(accession)
            envelope = (
                source_record(
                    "UniProt",
                    "entry",
                    {"accession": accession},
                    source["retrieved_at"],
                    (row.get("entryAudit") or {}).get("entryVersion"),
                    row,
                )
                if tuple(_names(row))
                and row.get("sequence")
                and row.get("features") is not None
                else self.entry(accession)
            )
            if not isinstance(envelope, PropertyAnswer) and not _entry_matches(
                envelope, accession
            ):
                coverage["status"] = "partial"
                continue
            if isinstance(envelope, PropertyAnswer):
                reason = envelope.status
                coverage["status"] = "partial"
            else:
                reason = _check_hints(envelope, self.hints)
                if reason is None:
                    exact.append(envelope)
                elif reason.endswith("_unverified"):
                    coverage["status"] = "partial"
            if reason != "source_taxon_differs":
                checks.append(
                    (accession, envelope, {"row": i, "status": reason or "exact"})
                )
        uniquely_verified = len(exact) == 1 and coverage["status"] == "complete"
        status = "ambiguous" if len(exact) > 1 else "unassigned"
        detail = {"coverage": coverage, "capture": source}
        return (
            exact[0] if uniquely_verified else PropertyAnswer(status=status),
            checks,
            detail,
        )

    def _exact(self, sequence):
        report = find_protein_candidates(
            sequence,
            taxon_id=self.hints.get("taxon_id"),
            uniparc_client=self.uniparc_client,
            uniprot_client=self.entries,
        )
        records = {v["accession"]: v.get("record") for v in report["verifications"]}
        checks = [
            (hit["accession"], records[hit["accession"]], hit["basis"])
            for hit in report["candidates"]
            if _check_hints(records[hit["accession"]], self.hints) is None
        ]
        reference_records = dict(self.references)
        source_error = report.get("search_error")
        if "name" in self.hints and "taxon_id" in self.hints:
            _, named, coverage = self.clues()
            report["name_search"] = coverage
            for accession, entry, basis in named:
                if basis["status"] == "exact" and entry["record"].get("sequence"):
                    records[accession] = entry
                    reference_records.setdefault(
                        accession,
                        {
                            "source": "UniProt",
                            "record": accession,
                            "version": entry["version"],
                            "sequence": entry["record"]["sequence"]["value"],
                        },
                    )
        current = {accession for accession, *_ in checks}
        comparisons = (
            _alignment_candidates(
                self.msm,
                {"instances": [{"chain_index": None, "observed_sequence": sequence}]},
                reference_records,
            )
            if reference_records
            else []
        )
        for comparison in comparisons:
            for match in comparison["candidates"]:
                accession = match["accession"]
                if accession in current:
                    continue
                entry = records.get(accession)
                if self.hints and (entry is None or _check_hints(entry, self.hints)):
                    continue
                reference = reference_records[accession]
                if entry and (
                    not _entry_matches(entry, accession)
                    or reference["source"] != "UniProt"
                    or (entry["record"].get("sequence") or {}).get("value")
                    != reference["sequence"]
                ):
                    entry = None
                checks.append(
                    (
                        accession,
                        entry,
                        {
                            **match,
                            "rule": comparison["rule"],
                            "scope": comparison["scope"],
                            "catalogue": comparison["catalogue"],
                        },
                    )
                )
        if source_error and not checks and report["status"] == "failed":
            status = (
                "not_queried"
                if source_error["type"] in {"OfflineError", "NotArchivedError"}
                else "unavailable"
            )
        else:
            status = "unassigned"
        return PropertyAnswer(status=status), checks, report

    def candidates(self, key, result, binding):
        answer, checks, detail = result
        candidates = [
            {
                "source": basis.get("source", "UniProt")
                if isinstance(basis, dict)
                else "UniProt",
                "record_id": accession,
                "basis": basis,
                "answer": self.property(key, entry)
                if entry is not None
                else PropertyAnswer(status="not_queried"),
            }
            for accession, entry, basis in checks
        ]
        if not isinstance(answer, PropertyAnswer):
            answer = self.property(key, answer, acquire_linked=True)
        return replace(
            answer, binding={**binding, "candidates": candidates, "search": detail}
        )
