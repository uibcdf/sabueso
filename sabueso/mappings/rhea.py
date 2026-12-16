"""Read source-defined Rhea sides and direction from an exact RDF record."""

import re
from copy import deepcopy

from sabueso.core.errors import ArgumentError, ConnectorError
from sabueso.core.source_assertion_store import (
    generate_source_assertion_id,
    make_source_assertion,
)

RH = "http://rdf.rhea-db.org/"
OBO = "http://purl.obolibrary.org/obo/"
LIMIT = 256
RULE = "rhea_reaction_participants@1"

# Count the master side memberships independently of the joins. A missing
# coefficient or compound description must never silently drop a participant.
_QUERY = """PREFIX rh: <http://rdf.rhea-db.org/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?reaction ?id ?type ?status ?equation ?base ?total ?side ?order ?role ?participant ?coefficient ?compound ?class ?accession ?name ?chebi ?location
WHERE {
  VALUES ?reaction { rh:@ID@ }
  ?reaction rh:accession ?id .
  OPTIONAL {
    { SELECT ?base (COUNT(*) AS ?total) WHERE {
       ?base (rh:directionalReaction|rh:bidirectionalReaction)? rh:@ID@ ; rh:side ?s .
       ?s rh:contains ?member
    } GROUP BY ?base }
    ?reaction rdfs:subClassOf ?type ; rh:status ?status ; rh:equation ?equation ; ?role ?side .
    VALUES ?type { rh:Reaction rh:DirectionalReaction rh:BidirectionalReaction }
    VALUES ?role { rh:side rh:substrates rh:products rh:substratesOrProducts }
    ?base rh:side ?side .
    ?side rh:curatedOrder ?order ; rh:contains ?participant ; ?coefficient ?participant .
    ?coefficient rdfs:subPropertyOf rh:contains .
    ?participant rh:compound ?compound .
    ?compound rh:name ?name ; rh:accession ?accession ; rdfs:subClassOf ?class .
    FILTER(STRSTARTS(STR(?class), STR(rh:)))
    OPTIONAL { ?participant rh:location ?location }
    OPTIONAL { ?compound rh:chebi ?chebi }
  }
} ORDER BY ?order ?participant LIMIT @LIMIT@"""
_VARIABLES = set(
    _QUERY.split("SELECT ", 1)[1].split("WHERE", 1)[0].replace("?", "").split()
)


def normalize(identifier):
    if not isinstance(identifier, str) or not re.fullmatch(
        r"(?:RHEA:)?[1-9][0-9]{0,9}", identifier, re.IGNORECASE | re.ASCII
    ):
        raise ArgumentError(
            "Expected RHEA:<number> or its numeric string.", argument="identifier"
        )
    return "RHEA:" + identifier.split(":")[-1]


def query_for(identifier):
    number = normalize(identifier).split(":")[1]
    return _QUERY.replace("@ID@", number).replace("@LIMIT@", str(LIMIT + 1))


def _term(row, field, prefix=None):
    term = row[field]
    text = term["value"]
    if (
        not isinstance(text, str)
        or not text.strip()
        or term["type"] != ("uri" if prefix else "literal")
    ):
        raise ValueError(f"invalid {field}")
    if prefix:
        if not text.startswith(prefix) or text == prefix:
            raise ValueError(f"invalid {field} namespace")
        return text[len(prefix) :]
    return text


def _coefficient(predicate):
    if re.fullmatch(r"contains[1-9][0-9]*", predicate):
        return int(predicate[8:])
    symbolic = {
        "containsN": "n",
        "contains2n": "2n",
        "containsNplus1": "n+1",
        "containsNminus1": "n-1",
    }
    if predicate not in symbolic:
        raise ValueError("unrecognized stoichiometry")
    return symbolic[predicate]


def _participant(row, base):
    side = _term(row, "side", RH)
    order = _term(row, "order")
    if (order, side) not in {("1", base + "_L"), ("2", base + "_R")}:
        raise ValueError("side identity or order differs from the master")
    token = _term(row, "participant", RH)
    compound = _term(row, "compound", RH)
    if not re.fullmatch(r"Compound_[0-9]+", compound) or not re.fullmatch(
        rf"Participant_{base}_compound_{compound[9:]}(?:_[A-Za-z0-9_]+)?", token
    ):
        raise ValueError("inconsistent participant and compound identities")
    accession = _term(row, "accession")
    kind = _term(row, "class", RH)
    ref = None
    if "chebi" in row or accession.startswith("CHEBI:"):
        if not re.fullmatch(r"CHEBI:[1-9][0-9]*", accession) or _term(
            row, "chebi", OBO
        ) != accession.replace(":", "_"):
            raise ValueError("inconsistent ChEBI identifiers")
        if kind == "SmallMolecule":
            ref = accession.lower()
    return {
        "side": "left" if order == "1" else "right",
        "role": {"substrates": "substrate", "products": "product"}.get(
            _term(row, "role", RH)
        ),
        "participant_id": token,
        "compound_id": compound,
        "accession": accession,
        "name": _term(row, "name"),
        "class": kind,
        "molecule_ref": ref,
        "location": _term(row, "location", RH) if "location" in row else None,
        "stoichiometry": _coefficient(_term(row, "coefficient", RH)),
    }


_DIRECTIONS = {
    ("Reaction", "side", "side"): "undefined",
    ("DirectionalReaction", "substrates", "products"): "left-to-right",
    ("DirectionalReaction", "products", "substrates"): "right-to-left",
    (
        "BidirectionalReaction",
        "substratesOrProducts",
        "substratesOrProducts",
    ): "bidirectional",
}


def project(payload, identifier):
    """Check all solutions before assigning either substrate or product."""
    identifier = normalize(identifier)
    number = identifier.split(":")[1]
    try:
        fields = payload["head"]["vars"]
        rows = payload["results"]["bindings"]
        if (
            not isinstance(fields, list)
            or len(fields) != len(_VARIABLES)
            or set(fields) != _VARIABLES
            or not isinstance(rows, list)
            or len(rows) > LIMIT
        ):
            raise ValueError("unexpected result columns or row limit exceeded")
        if not rows:
            return None
        base = _term(rows[0], "base", RH)
        kind = _term(rows[0], "type", RH)
        equation = _term(rows[0], "equation")
        if not re.fullmatch("[1-9][0-9]*", base) or (base == number) != (
            kind == "Reaction"
        ):
            raise ValueError("inconsistent reaction and master")
        sides = {}
        seen = set()
        participants = []
        for row in rows:
            if (
                set(row) - _VARIABLES
                or _term(row, "reaction", RH) != number
                or _term(row, "id") != identifier
                or _term(row, "type", RH) != kind
                or _term(row, "base", RH) != base
                or _term(row, "equation") != equation
                or _term(row, "status", RH) != "Approved"
                or _term(row, "total") != str(len(rows))
            ):
                raise ValueError("incomplete, unapproved or mixed reaction")
            part = _participant(row, base)
            key = (part["side"], part["participant_id"])
            role = _term(row, "role", RH)
            if key in seen or sides.setdefault(part["side"], role) != role:
                raise ValueError("duplicate membership or inconsistent direction")
            seen.add(key)
            participants.append(part)
        direction = _DIRECTIONS[kind, sides["left"], sides["right"]]
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        raise ConnectorError(f"Invalid Rhea reaction {identifier}: {exc}") from exc
    return {
        "rhea_id": identifier,
        "master_id": "RHEA:" + base,
        "equation": equation,
        "direction": direction,
        "participants": participants,
    }


def links(facts, subject):
    """Group explicit UniProt references for acquisition, preserving each context."""
    from sabueso.mappings.uniprot import _eco, _reaction

    grouped = {}
    path = "annotations.catalytic_activity"
    for fact in facts:
        if fact["field_path"] != path or fact["source"]["name"] != "UniProt":
            continue
        record = fact["source"]["record_id"]
        raw = fact["asserted_value"]
        if (
            fact["subject_ref"] != subject
            or subject != "uniprot:" + record
            or not isinstance(raw, dict)
            or raw.get("commentType") != "CATALYTIC ACTIVITY"
            or fact["id"] != generate_source_assertion_id("UniProt", record, path, raw)
        ):
            continue
        item = _reaction(raw)
        master = item["rhea_id"]
        if not master or not re.fullmatch(r"RHEA:[1-9][0-9]{0,9}", master):
            continue
        base = {
            "assertion_id": fact["id"],
            "master_id": master,
            "molecule": item.get("molecule"),
            "ec_number": item["ec_number"],
        }
        grouped.setdefault(master, []).append(
            dict(base, direction=None, eco=_eco(raw["reaction"].get("evidences")))
        )
        for row in item.get("physiological_reactions", []):
            ref = row.get("cross_reference", {})
            if ref.get("database") == "Rhea" and re.fullmatch(
                r"RHEA:[1-9][0-9]{0,9}", ref["id"]
            ):
                grouped.setdefault(ref["id"], []).append(
                    dict(base, direction=row["direction"], eco=row.get("eco", []))
                )
    return grouped


def matches(link, reaction):
    """A physiological claim must resolve to the stated parent and direction."""
    return reaction["master_id"] == link["master_id"] and (
        reaction["direction"]
        == ("undefined" if link["direction"] is None else link["direction"])
    )


def map_reaction(payload, identifier, retrieved_at, version):
    value = project(payload, identifier)
    if value is None:
        return None, []
    fact = make_source_assertion(
        "reaction",
        deepcopy(payload),
        "Rhea",
        value["rhea_id"].split(":")[1],
        retrieved_at,
    )
    fact["source_metadata"] = {"release": version}
    return dict(value, rule=RULE, source_assertion_ids=[fact["id"]]), [fact]
