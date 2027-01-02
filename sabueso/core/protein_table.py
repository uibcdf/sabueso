"""Presentation and selection context for flat protein property readings."""

from copy import deepcopy
from html import escape

from sabueso._private.argdigest import arg_digest

from .property_explanation import _by_state, native_protein_context
from .property_guidance import next_steps

RULE = "protein_table_selection@1"

# These are display preferences. Projectors still own every full row.
_COLUMNS = {
    "assay_constructs": (
        "role",
        "assay",
        "molecule_ref",
        "type",
        "normalized",
        "assay_variant",
        "structure_ref",
        "deposited_residues",
        "ligand_instances",
        "status",
        "reason",
    ),
    "assay_variants": (
        "role",
        "assay",
        "molecule_ref",
        "type",
        "normalized",
        "assay_variant",
        "status",
        "reason",
        "chain_labels",
        "feature_ids",
    ),
    "saved_assays": (
        "role",
        "molecule_ref",
        "source",
        "type",
        "relation",
        "normalized",
        "normalized_upper",
        "result_status",
        "pubmed",
        "pubmed_supported",
        "assay",
        "assay_variant",
        "site_status",
        "other_count",
    ),
    "protein_positions": (
        "reference",
        "reference_position",
        "residue",
        "molecule_index",
        "group_index",
        "captured_group_indices",
        "status",
        "reason",
        "sites",
        "site_ligands",
        "annotations",
    ),
    "paired_positions": (
        "subject_label",
        "comparator_label",
        "subject_sites",
        "comparator_sites",
    ),
    "ligand_profiles": (
        "category",
        "source",
        "provider",
        "endpoint",
        "relation",
        "value",
        "upper_value",
        "test_concentration",
        "activity_time",
        "result_status",
        "molecule_ref",
        "names",
        "role",
        "site_status",
        "site_count",
        "site_kinds",
        "entry_id",
        "construct",
        "composition",
    ),
    "ligand_site_links": (
        "source",
        "molecule_ref",
        "type",
        "relation",
        "normalized",
        "normalized_upper",
        "test_concentration",
        "activity_time",
        "result_status",
        "site_status",
        "site_kinds",
        "presence",
        "contact_pairs",
    ),
    "reported_sites": (
        "site",
        "kind",
        "source",
        "ligand_ref",
        "ligand_name",
        "residue_labels",
        "description",
        "structures",
        "support_status",
        "placement_status",
    ),
    "site_placements": (
        "input_index",
        "site_index",
        "molecule_index",
        "label_asym_id",
        "residue_label",
        "construct_position",
        "group_index",
        "status",
        "reason",
    ),
    "site_mutations": (
        "kind",
        "source",
        "original",
        "positions",
        "alternatives",
        "description",
        "binding_positions",
        "active_positions",
        "family_positions",
        "comparison_status",
    ),
    "enzyme_activity": (
        "category",
        "source",
        "role",
        "name",
        "molecule_ref",
        "regulator",
        "effect",
        "site_effect",
        "description",
        "endpoint",
        "relation",
        "value",
        "upper_value",
        "result_status",
        "entry_id",
        "construct",
        "composition",
        "positions",
        "original",
        "alternatives",
        "effect_scope",
        "reference_entry_id",
        "reference_value",
        "variant_value",
    ),
}


def _columns(name, rows):
    fields = list(_COLUMNS[name])
    if name == "reported_sites" and any(row.get("asym_id") for row in rows):
        fields.insert(fields.index("structures") + 1, "asym_id")
        if any(row.get("publication") for row in rows):
            fields.insert(fields.index("asym_id") + 1, "publication")
    if name == "site_placements":
        if any(not row["residue_label"] for row in rows):
            fields.insert(5, "reference_position")
        if all(row["input_index"] == row["molecule_index"] for row in rows):
            fields.remove("input_index")
    if (
        name
        not in (
            "protein_positions",
            "saved_assays",
            "assay_variants",
            "assay_constructs",
        )
        and len({row.get("protein_ref") for row in rows}) > 1
    ):
        fields.insert(0, "protein_ref")
    if name == "ligand_profiles" and any(not r.get("molecule_ref") for r in rows):
        fields.insert(2, "ligand_ref")
    if name in {"ligand_profiles", "ligand_site_links"}:
        if any(r.get("result_status") == "unsupported_unit" for r in rows):
            fields.insert(fields.index("result_status"), "source_readout")
        fields.extend(("assay_variant", "assay", "pubmed"))
        if any(r.get("pubmed") and r.get("pubmed_supported") is False for r in rows):
            fields.append("pubmed_supported")
    fields.extend(
        (
            "standard_deviation",
            "uncertainty_kind",
            "uncertainty_half_width",
            "uncertainty_lower",
            "uncertainty_upper",
            "uncertainty_level",
            "uncertainty_n",
            "protein_indices",
            "member_indices",
        )
    )
    # Never drop zero measurements or False flags.
    return [
        key
        for key in fields
        if any(
            r.get(key) is not None and (not isinstance(r[key], str) or r[key])
            for r in rows
        )
    ]


def _display(value, index, field, html):
    if value is None:
        return "-"
    text = " ".join(str(value).split())
    text = "".join(c if c.isprintable() else " " for c in text)
    # A truncated sentence can leave out a negation or an experimental condition.
    if isinstance(value, str) and len(text) > 44:
        if html:
            return f"<details><summary>Read {escape(field)}</summary>{escape(value)}</details>"
        return f"rows[{index}]['{field}']"
    return (escape(text) if html else text) or "-"


def _text_lines(header, cells):
    # Repeat the row index when the selected columns need a second block.
    lines = [header, *cells]
    widths = [max(map(len, col)) for col in zip(*lines)]
    start = 1
    while start < len(header):
        if start > 1:
            yield ""
        end = start + 1
        while (
            end < len(header)
            and sum(widths[start : end + 1]) + 2 * (end - start + 1) + widths[0] <= 100
        ):
            end += 1
        for line in lines:
            yield "  ".join(
                line[i].ljust(widths[i]) for i in (0, *range(start, end))
            ).rstrip()
        start = end


class ProteinTable(list[dict]):
    """A list of full records with a compact display and original selection details."""

    @property
    def _view(self):
        return self._selection.get("view", self._selection["property"])

    def summary(self):
        """Copy selected columns for every current row, keeping order and units."""
        fields = _columns(self._view, self)
        return [{k: deepcopy(row.get(k)) for k in fields} for row in self]

    def explain(self):
        """Explain the original selection and list local planning options in next_steps."""
        return deepcopy(self._selection)

    def _hint(self):
        steps = self._selection["next_steps"]
        if self._view == "site_placements" and self:
            return self._native_notes()
        if not steps:
            return ""
        if len(steps) > 1:
            return (
                f"\nSee rows.explain()['next_steps'] for {len(steps)} separate plans."
            )
        return "\n" + steps[0]["summary"] + "\nSee rows.explain()['next_steps']."

    def _native_notes(self):
        notes = dict.fromkeys(
            item["native"]["summary"]
            for item in self._selection["inputs"]
            if item.get("native", {}).get("summary")
        )
        return "\n" + " ".join(notes) if notes else ""

    def _preview(self, *, html=False):
        name = self._view
        scope = ", ".join(dict.fromkeys(a["status"] for a in self._selection["inputs"]))
        noun = "row" if len(self) == 1 else "rows"
        title = f"{name} ({len(self)} {noun})  Reading scope {scope}"
        preview = self[:5]
        columns = _columns(name, preview)
        cells = [
            [str(i), *(_display(row.get(k), i, k, html) for k in columns)]
            for i, row in enumerate(preview)
        ]
        help_text = f"Use rows[i] for all {len(self[0])} fields, .summary() for all rows and .explain() for scope."
        if len(self) > len(preview):
            help_text = f"{len(self) - len(preview)} more rows. " + help_text
        context = self._selection.get("assay_context")
        if context and context.get("variant_labels"):
            count = context["measurements"]
            labelled = count - context["without_variant_label"]
            help_text += f"\nVariant labels on {labelled} of {count} assay rows."
            if labelled < count:
                help_text += " Check descriptions for rows without labels."
        if name == "ligand_profiles" and any(
            r.get("site_count", 0) > 1 for r in preview
        ):
            help_text += "\nsite_count is the number of source observations. Check card.site_table() for contacts."
        if name == "assay_constructs":
            help_text += "\nRead deposited_chains for the sequence check and deposited_sites for reported contacts."
            help_text += "\nThe site records describe the deposit. The assay retains its own scope."
        if name == "assay_variants":
            help_text += (
                "\nRead the original assay description and sequence in rows[i]."
            )
            help_text += "\nChain labels use the recorded chain start. Check the experiment for construct details."
        if name == "saved_assays":
            help_text += "\nSites belong to the ligand profile. Other counts cover the same form and endpoint in the other role."
            help_text += "\nRead each measurement and its sources in rows[i]."
        if name == "protein_positions":
            if any(row.get("captured_groups") is not None for row in self):
                help_text += "\nRecorded group indices belong to the original model. Only captured groups are available."
            elif any(row["molecule_index"] is not None for row in self):
                help_text += "\nUse rows.group_indices() for placed groups only."
            help_text += (
                "\nEach observation keeps the original item index and citations."
            )
        if name == "paired_positions":
            help_text += "\nPairs follow the supplied map. Scientific correspondence has not been validated."
        if name == "site_placements":
            help_text += "\nReference and construct positions start at 1. Molecule and group indices start at 0."
            help_text += "\nUse input_index and site_index to find the cited observation. Placement alone does not establish contact."
        if context and context["shared_values"]:
            if any(
                g["identity"] == "different_anchors" for g in context["shared_values"]
            ):
                help_text += "\nSame PMID and value with different chemical keys."
            else:
                help_text += "\nCheck for source overlap before counting experiments."
            help_text += " See rows.explain()['assay_context']."
        return title, ["i", *columns], cells, help_text + self._hint()

    def __repr__(self):
        if not self:
            name = self._view
            if self._selection["matched"]:
                return f"{name} (list cleared)"
            message = (
                f"{name} (0 rows)  "
                + self._selection["summary"]
                + " Use .explain() for scope."
            )
            return message + self._hint()
        title, header, cells, help_text = self._preview()
        return "\n".join([title, *_text_lines(header, cells), help_text])

    def _repr_html_(self):
        if not self:
            return f"<p>{'<br>'.join(escape(repr(self)).splitlines())}</p>"
        title, header, cells, hint = self._preview(html=True)
        headings = "".join(
            f'<th scope="col" title="{escape(h)}">{escape(h).replace("_", "_<wbr>")}</th>'
            if self._view == "site_placements"
            else f'<th scope="col">{escape(h)}</th>'
            for h in header
        )
        body = "".join(
            "<tr>" + "".join(f"<td>{value}</td>" for value in row) + "</tr>"
            for row in cells
        )
        return (
            f"<table><caption>{escape(title)}</caption><thead><tr>{headings}</tr></thead>"
            f"<tbody>{body}</tbody></table><p>{'<br>'.join(escape(hint).splitlines())}</p>"
        )

    def _repr_pretty_(self, printer, cycle):
        printer.text("..." if cycle else repr(self))


class SiteTable(ProteinTable):
    """One source observation per site with a separate native residue view."""

    def placements(self) -> ProteinTable:
        """Read the original selection by input, site and reference position.

        Repeated molecule indices keep their own input_index. Only placed
        positions supply a group_index. This view locates reference residues,
        independently of any deposited ligand contacts.
        """
        rows = ProteinTable(
            {**site, **position}
            for copies in self._copies
            for site, positions in copies
            for position in positions
        )
        rows._selection = {
            **self._selection,
            "view": "site_placements",
            "rule": "site_placement_table@1",
            "matched": len(rows),
            "next_steps": [],
        }
        if rows:
            placed = sum(r["status"] == "placed" for r in rows)
            rows._selection["summary"] = (
                f"Located {placed} of {len(rows)} residue observations in the selected molecules."
            )
        elif self._selection["matched"]:
            rows._selection.update(
                reason="no_native_placements",
                summary="The selected sites have no native placements. Query the protein with molecular_system to check individual copies.",
            )
        return rows

    def _hint(self):
        hint = super()._hint()
        if any(self._copies):
            hint = (
                "\nUse rows.placements() for reference positions and group indices by molecule."
                + hint
            )
            hint += self._native_notes()
        return hint


class LigandTable(ProteinTable):
    """Ligand observations with a local reading of the individual assays."""

    @arg_digest()
    def review_assays(
        self,
        *,
        pubmed=None,
        assay_description=None,
        assay_variant=None,
        skip_digestion=False,
    ) -> list[dict]:
        """Read direct assay descriptions beside their values, optionally by PMID.

        Pass a positive PMID as an integer, digits or "pubmed:<id>" to select
        a supported citation. Return detached rows with their original table
        index. Highlight literal differences between two assays of the same
        reported form and endpoint in one paper.
        Use assay_description for a case-insensitive literal substring and
        assay_variant for an exact structured label. Both filters may be
        combined. Missing descriptions and labels remain visible in coverage.
        No participants or binding sites are inferred from text or target assignment.
        """
        from .ligand_assay_review import review

        return review(
            self,
            pubmed,
            compare="assay_context" in self._selection,
            assay_description=assay_description,
            assay_variant=assay_variant,
        )

    def _hint(self):
        hint = super()._hint()
        scope = self._selection.get("site_filter")
        if scope:
            site = self._selection["filters"]["site"]
            count = self._selection["matched"]
            total = scope["before"]
            noun = "row" if total == 1 else "rows"
            lines = [f"Site filter {site!r} kept {count} of {total} {noun}."]
            if not scope["same_capture"]:
                lines.append(
                    "Check the inputs separately. These rows span different captures."
                )
            elif not count and total == len(scope["examples"]):
                from .ligand_assay_review import excluded_assay_line

                for row in scope["examples"]:
                    if row.get("category", "assay") == "assay":
                        lines.append("Excluded assay  " + excluded_assay_line(row))
            lines.append(
                "See rows.explain()['site_filter'] for excluded examples and sources. "
                "Omit only site to read all these rows."
            )
            hint = "\n" + "\n".join(lines) + hint
        if self and any(r.get("category", "assay") == "assay" for r in self):
            hint += "\nCheck the measured interaction with rows.review_assays() or rows.review_assays(pubmed=...)."
        return hint

    def _component_entries(self):
        """Show a common inventory only for a single, unchanged capture."""
        if (
            self
            or self._selection["matched"]
            or self._selection["reason"] != "not_linked"
            or not self._selection.get("site_filter", {}).get("same_capture")
        ):
            return []
        inputs = self._selection["inputs"]
        scope = inputs[0].get("pdb_entry_scope")
        if not scope or any(
            item.get("pdb_entry_scope") != scope for item in inputs[1:]
        ):
            return []
        return scope["entries"]

    def __repr__(self):
        preview = super().__repr__()
        entries = self._component_entries()
        if not entries:
            return preview
        lines = [
            f"PDB component records ({len(entries)})",
            "A deposited component alone cannot establish a binding site.",
        ]
        for entry in entries[:10]:
            codes = ", ".join(entry["component_ids"])
            lines.append(
                f"  {entry['pdb_id']}  {entry['component_status']}  {codes}".rstrip()
            )
        if len(entries) > 10:
            lines.append("See rows.explain()['inputs'] for the full inventory.")
        return preview + "\n" + "\n".join(lines)

    def _repr_html_(self):
        preview = super()._repr_html_()
        entries = self._component_entries()
        if not entries:
            return preview
        body = "".join(
            f'<tr><th scope="row">{escape(entry["pdb_id"])}</th>'
            f"<td>{escape(entry['component_status'])}</td>"
            f"<td>{escape(', '.join(entry['component_ids']))}</td></tr>"
            for entry in entries[:10]
        )
        return (
            preview
            + f"<details><summary>PDB component records ({len(entries)})</summary>"
            + ("<p>Showing the first 10 entries.</p>" if len(entries) > 10 else "")
            + "<p>A deposited component alone cannot establish a binding site.</p>"
            + "<table><thead><tr><th>PDB</th><th>Status</th><th>Components</th></tr></thead>"
            + f"<tbody>{body}</tbody></table>"
            + "<p>All entries and sources are in <code>rows.explain()['inputs']</code>.</p></details>"
        )


def unchecked_section(answers, area):
    """Distinguish a missing request from a recorded gap on this specific area."""
    providers = set()
    for answer in answers:
        rows = [c for c in answer.coverage if c.get("area") == area]
        if not rows or any(c.get("state") != "not_queried" for c in rows):
            return {}
        providers.update(c["source"] for c in rows)
    missing = {
        g["source"] for a in answers for g in a.request_gaps if g["area"] == area
    }
    if missing:
        return dict(
            reason="request_gap",
            summary=f"Recorded requests have gaps for {', '.join(sorted(missing))}. Check request_gaps in the inputs.",
        )
    sources = ", ".join(sorted(providers))
    hint = ""
    if area == "annotations.enzyme_kinetics" and providers == {"SABIO-RK"}:
        option = answers[0].explain()["separate_options"].get("SABIO-RK")
        if option:
            hint = f" Request {option}=True explicitly to include kinetic experiments."
    return dict(
        reason="not_queried", summary=f"No query was recorded for {sources}.{hint}"
    )


def _selection(name, answers, filters, count):
    inputs = [
        {
            "subject_ref": a.subject_ref,
            "member_indices": list(a.member_indices),
            "molecule_index": (a.binding or {}).get("molecule_index"),
            "ligand_deck_snapshot": (a.binding or {}).get("ligand_deck_snapshot"),
            "selection_rule": a.selection_rule,
            "status": a.status,
            "reason": a.reason,
            "coverage_by_state": _by_state(a),
            "request_gaps": deepcopy(list(a.request_gaps)),
            "gaps": deepcopy((a.binding or {}).get("gaps", {})),
        }
        for a in answers
    ]
    result = {
        "rule": RULE,
        "property": name,
        "matched": count,
        "filters": filters,
        "inputs": inputs,
        "reason": None,
        "suggestions": {},
    }
    for item, answer in zip(inputs, answers, strict=True):
        if scope := (answer.binding or {}).get("pdb_entry_scope"):
            item["pdb_entry_scope"] = deepcopy(scope)
        if native := native_protein_context(answer):
            item["native"] = native
    if count:
        noun = "row" if count == 1 else "rows"
        result["summary"] = f"Matched {count} {noun} in this reading."
    elif not answers:
        result.update(
            reason="empty_input", summary="The selection contained no subjects."
        )
    elif not any(a.value for a in answers):
        states = {a.status for a in answers}
        result.update(
            reason=next(iter(states)) if len(states) == 1 else "mixed_coverage",
            summary=" ".join(dict.fromkeys(a.explain()["summary"] for a in answers)),
        )
    else:
        result.update(
            reason="no_match", summary="No captured observations matched all filters."
        )
    return result


def project_table(
    name, reading, project, *, explain_empty=None, **filters
) -> ProteinTable:
    """Run one projector, keeping identifiers and coverage without retaining the input graph."""
    answers = reading if isinstance(reading, (list, tuple)) else [reading]
    table_type = {
        "reported_sites": SiteTable,
        "ligand_site_links": LigandTable,
        "ligand_profiles": LigandTable,
    }.get(name, ProteinTable)
    rows = table_type(project(answers, **filters))
    selected = {k: v for k, v in filters.items() if v is not None}
    rows._selection = _selection(name, answers, selected, len(rows))
    if explain_empty and answers and not rows:
        rows._selection.update(explain_empty(answers, selected))
    rows._selection["next_steps"] = (
        []
        if rows._selection.get("filter_conflict")
        else next_steps(answers, selected, rows._selection["reason"])
    )
    return rows
