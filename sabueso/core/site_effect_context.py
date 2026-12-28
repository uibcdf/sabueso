"""Verify the records selected by a human reader of a site-effect passage."""

from copy import deepcopy
from functools import cached_property

from sabueso.mappings.uniprot import map_protein

from .errors import ArgumentError
from .ligand_observations import _identity_index, _verified_measurement
from .ligand_report import _original
from .ligand_site_scope import equal
from .site_mutations import _problem
from .snapshot import canonical_json, digest

MEASUREMENT = "site-measurement@1:"
MUTATION = "site-mutation@1:"


def _citation(card, measurement, publication):
    """Check the article locator against its source, independently of the deposit."""
    doc = measurement["document_record"]
    if measurement["source"] == "BindingDB":
        # A BindingDB DOI may identify the dataset. The PMID names the paper.
        return bool(doc.get("pubmed") and publication == "pubmed:" + doc["pubmed"])
    facts = [
        fact
        for key in measurement["source_assertion_ids"]
        if (fact := _original(card, key, "relationships.has_bioactivity"))
    ]
    if len(facts) != 1:
        return False
    fact = facts[0]
    native = fact.get("source_metadata", {}).get("chembl_document") or {}
    identifier = fact["asserted_value"]["activity"].get("document_chembl_id")
    if (
        not identifier
        or native.get("document_chembl_id") != identifier
        or not equal(native.get("src_id"), 1)
        or doc.get("pubmed")
        != (str(native["pubmed_id"]) if native.get("pubmed_id") else None)
        or doc.get("doi") != (native.get("doi") or None)
    ):
        return False
    return bool(
        (doc["pubmed"] and publication == "pubmed:" + doc["pubmed"])
        or (doc["doi"] and publication.casefold() == "doi:" + doc["doi"].casefold())
    )


class SiteContext:
    """Resolve only explicitly cited records, sharing a single local reading."""

    def __init__(self, card, pin, deck, report):
        self.card = card
        self.pin = pin
        self.deck = deck
        self.report = report
        self.measurement_sources = set()
        self.change_coverage = []

    @cached_property
    def identities(self):
        return _identity_index(self.card, self.deck)

    @cached_property
    def changes(self):
        from .effect_properties import _mutations

        answer = _mutations(self.card, self.pin, True)
        self.change_coverage = answer.coverage
        return answer.value or ()

    def coverage(self):
        """Expose the source areas checked for the selected records only."""
        yield from self.change_coverage
        for entry in self.report["coverage"]:
            if (
                entry["area"] == "relationships.has_bioactivity"
                and entry["source"] in self.measurement_sources
            ):
                yield entry

    def _measurement(self, row, publication, ref):
        matches = [
            m
            for group in self.report["items"]
            for m in group["measurements"]
            if m["relationship_id"] == ref
        ]
        self.measurement_sources.update(m["source"] for m in matches)
        if (
            len(matches) != 1
            or matches[0]["copy"]
            or not _verified_measurement(self.card, matches[0])
        ):
            raise ArgumentError(
                "Expected a single original direct measurement.",
                argument="measurement_ref",
            )
        measurement = matches[0]
        if not _citation(self.card, measurement, publication):
            raise ArgumentError(
                "The selected measurement must cite this article.",
                argument="publication",
            )
        links, anchors = self.identities
        records = [row["ligand_ref"], measurement["molecule_ref"]]
        keys = anchors[records[0]]
        if len(keys) != 1 or keys != anchors[records[1]]:
            raise ArgumentError(
                "The ligand Deck must verify one shared chemical identity for the deposit and the tested form.",
                argument="ligand_deck",
            )
        identity = {
            "anchor": next(iter(keys)),
            "support": [
                {"record": record, "deck_links": deepcopy(links[record])}
                for record in records
            ],
        }
        return deepcopy(measurement), identity

    def _mutation(self, publication, ref):
        canonical = self.report["canonical_reference"]
        matches = [c for c in self.changes if c["source_assertion_ids"] == [ref]]
        if len(matches) != 1 or _problem(
            matches[0],
            canonical,
            (self.card.get("sequence.primary") or {}).get("value"),
        ):
            raise ArgumentError(
                "Expected one change on the verified canonical sequence.",
                argument="mutation_ref",
            )
        change = matches[0]
        field = "features_positional." + change["kind"]
        fact = _original(self.card, ref, field)
        if (
            not fact
            or fact["subject_ref"] != canonical["sequence_ref"]
            or fact["source"]["name"] != "UniProt"
        ):
            raise ArgumentError(
                "Expected the original UniProt change.", argument="mutation_ref"
            )
        # Reproject the whole feature, including all alternatives and citations.
        native = fact["asserted_value"]
        mapped = map_protein(
            {"primaryAccession": fact["source"]["record_id"], "features": [native]},
            fact["retrieved_at"],
        )
        qualifiers = fact["source_metadata"]
        evidence = next(
            (
                a["source_metadata"].get("eco", [])
                for a in mapped["source_assertions"]
                if a["id"] == ref
            ),
            [],
        )
        if (
            not equal(native, qualifiers.get("uniprot_feature"))
            or not equal(mapped["features"].get(field), [change["annotation"]])
            or not equal(evidence, qualifiers.get("eco", []))
            or not any(
                e.get("source") == "PubMed"
                and "pubmed:" + str(e.get("id")) == publication
                for e in evidence
            )
        ):
            raise ArgumentError(
                "The original change must cite this article.", argument="mutation_ref"
            )
        return deepcopy(change)

    def select(self, row, publication, measurement_ref, mutation_ref):
        """Bind one passage to its complete inputs without using the current Card pin."""
        data, refs = {}, []
        if measurement_ref is not None:
            m, identity = self._measurement(row, publication, measurement_ref)
            data.update(measurement=m, identity=identity)
            refs.append(MEASUREMENT + measurement_ref)
            # Reordering the Deck is harmless. A different bridge requires review.
            witnesses = {
                s["record"]: sorted(
                    {
                        k
                        for link in s["deck_links"]
                        for k in link["source_assertion_ids"]
                    }
                )
                for s in identity["support"]
            }
            refs.append(
                "site-document@1:" + digest(canonical_json(m["document_record"]))
            )
            refs.append(
                "site-identity@1:"
                + digest(canonical_json([identity["anchor"], witnesses]))
            )
            refs.extend("site-input@1:" + k for k in m["source_assertion_ids"])
        if mutation_ref is not None:
            change = self._mutation(publication, mutation_ref)
            data.update(mutation=change)
            refs.append(MUTATION + mutation_ref)
            canonical = self.report["canonical_reference"]
            refs.extend("site-input@1:" + k for k in canonical["inputs"])
            refs.append(
                "site-sequence@1:"
                + digest(
                    canonical_json(
                        [
                            canonical["sequence_versions"],
                            change["support"][0]["sequence_version"],
                        ]
                    )
                )
            )
        return data, refs
