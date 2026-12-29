"""Reproduce the TcTIM ligand report offline from the public checkout fixtures."""

import argparse
import csv
import json
from collections import Counter
from hashlib import sha256
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

import sabueso as sab
from sabueso.resolver import EntityResolver, FixtureRCSBClient, FixtureUniProtClient
from sabueso.tools.db import (
    bindingdb,
    brenda,
    chembl,
    interpro,
    pdb_ccd,
    pdbe_kb,
    unichem,
)


def capture(fixtures, *, complete=True, target_client=None):
    """Return the original Card, ligand Deck and tested-form reading."""
    fixtures = Path(fixtures)
    molecules = chembl.FixtureChEMBLClient(fixtures)
    card = sab.get_card(
        "P52270",
        resolver=EntityResolver(
            FixtureUniProtClient(fixtures), rcsb_client=FixtureRCSBClient(fixtures)
        ),
        structures=["1SUX"],
        ligand_sites=True,
        pdbe_kb_client=pdbe_kb.FixturePDBeKBClient(fixtures),
        family_sites=True,
        interpro_client=interpro.FixtureInterProClient(fixtures),
        chembl={},
        chembl_client=target_client or molecules,
        bindingdb={},
        bindingdb_client=bindingdb.FixtureBindingDBClient(fixtures),
        brenda=True,
        brenda_client=brenda.FixtureBrendaClient(fixtures),
        unichem_client=unichem.FixtureUniChemClient(fixtures),
    )
    deck = sab.ligand_deck(
        card,
        structure_ligands="all",
        chembl_client=molecules,
        ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
    )
    reading = card.proteins.ligand_site_links(ligand_deck=deck, output="both")
    if complete:
        deck = card.enrich_ligand_deck(
            deck,
            plan=sab.plan_ligand_deck(reading),
            chembl_client=chembl.FixtureChEMBLClient(fixtures / "rhea"),
            unichem_client=unichem.FixtureUniChemClient(fixtures),
            ccd_client=pdb_ccd.FixtureCCDClient(fixtures),
        )
        reading = card.proteins.ligand_site_links(ligand_deck=deck, output="both")
    return card, deck, reading


def assay_capture(fixtures, *, complete=True):
    """Reproduce the newer response using the unchanged fields stored only once."""
    fixtures = Path(fixtures)
    filename = "CHEMBL5834.json"
    base = json.loads((fixtures / "chembl" / filename).read_text())
    extra = json.loads((fixtures / "assay_context" / filename).read_text())
    props = extra["activity_properties"]
    record = {
        k: base[k]
        for k in ("activities", "assays", "documents", "total_count", "truncated")
    }
    for row in record["activities"]:
        row["activity_properties"] = props[str(row["activity_id"])]
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True).encode()
    if sha256(payload).hexdigest() != extra["record_sha256"]:
        raise ValueError("The restored target record differs from the public capture.")
    with TemporaryDirectory() as folder:
        path = Path(folder) / "chembl" / filename
        path.parent.mkdir()
        path.write_text(json.dumps(dict(record, version=extra["version"])))
        client = chembl.FixtureChEMBLClient(
            folder, retrieved_at=extra["retrieved_at_original"]
        )
        return capture(fixtures, complete=complete, target_client=client)


def review_assays(reading):
    """Read each original source row before comparing its assay context."""
    rows = sab.ligand_table(reading, endpoint="IC50")
    context = rows.explain()["assay_context"]
    print("IC50 rows", context["measurements"], "PMIDs", context["supported_pmids"])
    print("Time coverage", context["activity_time_statuses"])
    print("Description coverage", context["description_statuses"])
    print(
        "Shared values", dict(Counter(g["identity"] for g in context["shared_values"]))
    )
    for group in context["shared_values"]:
        if group["identity"] != "different_anchors":
            continue
        print("Review tested forms for PMID", group["pubmed"])
        for i in group["row_indices"]:
            r = rows[i]
            print(r["molecule_ref"], r["anchors"], r["normalized"])
            print("  Parent", r["parent_ref"], "Time", r["activity_time"])
            print(" ", r["assay"] or "-", r["assay_description"] or "-")


def read(fixtures, *, complete=True):
    card, deck, reading = capture(fixtures, complete=complete)
    return card.ligand_report(deck), reading


def coverage(report, reading, deck):
    """Count form records, anchored identities and measurements on separate axes."""
    if report["ligand_deck_snapshot"] != deck.snapshot_id():
        raise ValueError("Use the ligand Deck that produced this comparison.")
    forms = [r for r in entries(report, reading) if r["measurements"]]
    anchored = [r for r in forms if r["identity_status"] == "anchored"]
    tested = {r["ligand_ref"] for r in anchored}
    linked = {r["ligand_ref"] for r in anchored if r["sites"]}
    observations = [(r["ligand_ref"], m) for r in forms for m in r["measurements"]]
    endpoints = {}
    for kind in ("Kd", "Ki", "IC50", "Inhibition"):
        rows = [(key, m) for key, m in observations if m["type"] == kind]
        exact = {
            key
            for key, m in rows
            if m["relation"] == "=" and m["result_status"] == "quantified"
        } & tested
        endpoints[kind] = {
            "rows": len(rows),
            "exact_identities": len(exact),
            "exact_with_site": len(exact & linked),
            "relations": dict(
                Counter(m["relation"] or m["result_status"] for _, m in rows)
            ),
        }
    fields = deck.get(
        inchikey=True,
        molecular_formula=True,
        molecular_weight=True,
        logp=True,
        pubchem_cid=True,
        chembl_id=True,
        isomeric_smiles=True,
        output="both",
    )
    keys = [f"inchikey:{answer.value}" for answer in fields.pop("inchikey")]
    statuses = {
        name: dict(
            Counter(
                answer.status
                for key, answer in zip(keys, values, strict=True)
                if key in tested
            )
        )
        for name, values in fields.items()
    }
    return {
        "tested_forms": len(forms),
        "anchored_forms": len(anchored),
        "tested_identities": len(tested),
        "with_site": len(linked),
        "site_only": sum(
            not i["measurements"] and bool(i["sites"]) for i in report["items"]
        ),
        "activity_rows": dict(Counter(m["source"] for _, m in observations)),
        "results": dict(Counter(m["result_status"] for _, m in observations)),
        "endpoints": endpoints,
        "descriptor_status": statuses,
        "logp_methods": dict(
            Counter(
                row["method"]
                for k, values in zip(keys, fields["logp"], strict=True)
                if k in tested
                for row in values.value or []
            )
        ),
    }


def entries(report, reading):
    """Show each tested record separately, even when the report groups a molecule."""
    if (
        report["card_ref"] != reading.subject_ref
        or report["ligand_deck_snapshot"] != reading.binding["ligand_deck_snapshot"]
    ):
        raise ValueError("The report and comparison must use the same Card and Deck.")
    names = {i["ligand_ref"]: i["names"] for i in report["items"]}
    comparisons = {r["molecule_ref"]: r for r in sab.ligand_table(reading)}
    for form in reading.value:
        ref = form["molecule_ref"]
        row = comparisons[ref]
        key = row["anchors"] if row["identity_status"] == "anchored" else ref
        sites = form["binding_sites"]
        status = row["site_status"]
        yield {
            "ligand_ref": key,
            "records": [ref],
            "names": names.get(key, []),
            "identity_status": row["identity_status"],
            "identity_assertions": row["identity_assertion_ids"],
            "site_status": status,
            "site_filter": "linked"
            if sites
            else "not_linked"
            if status == "not_linked"
            else "unresolved",
            "sites": sites,
            "measurements": form["ligand_measurements"],
            "reported_actions": sorted(
                {
                    m["reported_action"]["action_type"]
                    for m in form["ligand_measurements"]
                    if m["reported_action"]
                }
            ),
        }
    for item in report["items"]:
        if not item["measurements"]:
            yield {**item, "site_filter": "site_only"}


def _contact(site):
    positions = ", ".join(map(str, site["positions"] or []))
    label = " · ".join(filter(None, (site["ligand_ref"], site.get("source"))))
    return f"{label} ({', '.join(site['structures'])}) {positions}"


def rows(items):
    """One line per source record, keeping structural-only observations visible."""
    for item in items:
        for m in item["measurements"] or [{}]:
            assay, doc = m.get("assay_record") or {}, m.get("document_record") or {}
            yield {
                "ligand": item["ligand_ref"],
                "records": " | ".join(item["records"]),
                "names": " | ".join(item["names"]),
                "identity_status": item.get("identity_status"),
                "identity_assertions": item.get("identity_assertions"),
                "site_status": item["site_status"],
                "contacts": " | ".join(map(_contact, item["sites"])),
                "action": (m.get("reported_action") or {}).get("action_type"),
                "tested_form": m.get("molecule_ref"),
                "parent": m.get("parent_ref"),
                "endpoint": m.get("type"),
                "relation": m.get("relation"),
                "value": m.get("value"),
                "unit": m.get("units"),
                "result": m.get("result_status"),
                "provider": m.get("source"),
                "activity": m.get("activity_id"),
                "assay": m.get("assay"),
                "assay_description": assay.get("description"),
                "PMID": doc.get("pubmed"),
                "DOI": doc.get("doi"),
                "group": m.get("group"),
                "relationship": m.get("relationship_id"),
                "activity_assertions": " | ".join(m.get("source_assertion_ids", [])),
                "site_assertions": " | ".join(
                    a for s in item["sites"] for a in s["source_assertion_ids"]
                ),
            }


def _result(m):
    if m["result_status"] != "quantified":
        return m["type"] + " · " + m["result_status"].replace("_", " ")
    return f"{m['type']} {m['relation'] or ''} {m['value']:g} {m['units']}"


def _entry(item):
    def text(values):
        return "<br>".join(escape(str(v)) for v in values)

    records = text(item["records"])
    sites = text(map(_contact, item["sites"]))
    group = item["site_filter"]
    label = {
        "linked": "Site linked",
        "not_linked": "No match in compared sites",
        "unresolved": item["site_status"].replace("_", " ").capitalize(),
        "site_only": "Site only",
    }[group]
    details = []
    tags = {group, *item["reported_actions"]}
    for m in item["measurements"]:
        if m["result_status"] == "quantified":
            tags.add(m["type"])
        doc = m["document_record"] or {}
        pmid = str(doc.get("pubmed") or "")
        link = (
            f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/">PMID {pmid}</a>'
            if pmid.isdecimal()
            else ""
        )
        assay = m["assay_record"] or {}
        details.append(
            f"<details><summary>{escape(_result(m))} · {escape(m['source'])}</summary>"
            f"{text([m['molecule_ref'], assay.get('description') or 'Protocol unavailable', m['assay'] or m['activity_id']])} {link}</details>"
        )
    return (
        f'<tr data-tags="{escape(" ".join(sorted(tags)))}">'
        f"<td><strong>{records}</strong><small>{text(item['names'])}</small></td>"
        f'<td><strong class="{group}">{escape(label)}</strong><small>{sites}</small></td>'
        f"<td>{text(item['reported_actions']) or '—'}</td>"
        f"<td>{''.join(details) or 'No assay linked'}</td></tr>"
    )


def _modulators(report, directory):
    """Keep roles independent of the measured forms in the main table."""
    if "enzyme_modulators" not in report:
        return ""
    roles = report["enzyme_modulators"]
    entries = []
    with (directory / "tctim_modulators.tsv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream, delimiter="\t")
        keys = ("enzyme_id", "role_id", "effect", "compound_id", "compound_name")
        writer.writerow(
            [*keys, "shared_reference_id", "shared_pmid", "source_assertion_ids"]
        )
        for role in roles:
            leads = []
            for ref in role["shared_references"] or [{}]:
                pmid = ref.get("pubmed_id")
                writer.writerow(
                    [
                        *(role[k] for k in keys),
                        ref.get("reference_id"),
                        pmid,
                        " | ".join(role["source_assertion_ids"]),
                    ]
                )
                if pmid and pmid.isdecimal():
                    leads.append(
                        f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/">PMID {pmid}</a>'
                    )
                elif ref:
                    leads.append("Reference " + escape(ref["reference_id"]))
            entries.append(
                f"<li><strong>{escape(role['compound_name'] or 'Unspecified compound')}</strong>"
                f" · {escape(role['effect'])} · BRENDA {escape(role['role_id'])}"
                f" · {', '.join(leads) or 'No shared reference'}</li>"
            )
    return (
        f"<details><summary>BRENDA enzyme modulators ({len(roles)})</summary>"
        "<p>These roles are linked to P52270. The references appear on both the enzyme "
        "and the role. Check the paper for the experimental context. "
        "Names alone cannot link a role to a form or site in the table.</p>"
        f"<ul>{''.join(entries)}</ul>"
        '<small>BRENDA, DSMZ Digital Diversity · <a href="https://doi.org/10.1093/nar/gkaf1113">'
        'Hauenstein et al. (2026)</a> · <a href="https://creativecommons.org/licenses/by/4.0/">'
        "CC BY 4.0</a> · Grouped by role and compound.</small></details>"
    )


def export(report, reading, directory):
    directory.mkdir(parents=True, exist_ok=True)
    items = sorted(
        entries(report, reading),
        key=lambda i: (not i["sites"], not i["reported_actions"], i["records"]),
    )
    data = list(rows(items))
    with (directory / "tctim.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data[0], delimiter="\t")
        writer.writeheader()
        writer.writerows(data)
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    counts = Counter(i["site_filter"] for i in items)
    summary = (
        f"{len(reading.value)} tested forms · {sum(bool(r['tested_form']) for r in data)} measurements"
        f" · {counts['linked']} linked · {counts['unresolved']} unresolved"
        f" · {counts['site_only']} site only"
    )
    annotations = "".join(
        "<li>"
        + escape((a["description"] or a["kind"]).replace("_", " "))
        + " · "
        + escape(a["source"])
        + " · "
        + ", ".join(map(str, a["positions"] or []))
        + "</li>"
        for a in report["annotated_sites"]
    )
    page = (
        template.replace(
            "<!-- rule -->", escape(f"{report['rule']} · {reading.selection_rule}")
        )
        .replace("<!-- counts -->", summary)
        .replace("<!-- annotations -->", annotations)
        .replace("<!-- modulators -->", _modulators(report, directory))
        .replace("<!-- entries -->", "\n".join(map(_entry, items)))
    )
    (directory / "tctim.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    display = parser.add_mutually_exclusive_group()
    display.add_argument(
        "--coverage", action="store_true", help="Print coverage as JSON."
    )
    display.add_argument(
        "--assays", action="store_true", help="Compare IC50 rows in the newer capture."
    )
    parser.add_argument(
        "--output", type=Path, help="Write HTML and TSV files in this directory."
    )
    parser.add_argument(
        "--initial",
        action="store_true",
        help="Keep the initial ligand Deck before adding missing records.",
    )
    args = parser.parse_args()
    build = assay_capture if args.assays else capture
    card, deck, reading = build("temp_data", complete=not args.initial)
    if args.assays:
        review_assays(reading)
        if args.output:
            export(card.ligand_report(deck), reading, args.output)
        raise SystemExit(0)
    report = card.ligand_report(deck)
    if args.coverage:
        print(json.dumps(coverage(report, reading, deck), indent=2))
        if args.output:
            export(report, reading, args.output)
        raise SystemExit(0)
    for item in entries(report, reading):
        if (
            item["sites"]
            or item["reported_actions"]
            or any(m["type"] == "Kd" for m in item["measurements"])
        ):
            print(item["records"], item["site_status"], item["reported_actions"])
            for m in item["measurements"]:
                print(" ", _result(m), m["source"], m["assay"] or m["activity_id"])
    if args.output:
        export(report, reading, args.output)
