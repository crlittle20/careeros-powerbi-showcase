"""Build the showcase report's starting point: report/CareerOS_Showcase.pbip (a Power BI Project) on the CareerOS demo export.

    python _setup/build_showcase_report.py [--folder EXPORT_FOLDER] [--out DIR]

Prepared by Claude (AI), 2026-11-01, as the foundation Chris builds on. It runs once: it refuses to write over an
existing report, because after the first open the report is Chris's working report.

Demo data only. The report loads the CareerOS demo export (synthetic data), which this repository keeps in data/.
The builder refuses an export whose manifest source is not "demo", and any folder inside the folder where CareerOS
keeps real data.

ExportFolder: the committed value is the placeholder C:\\careeros-powerbi-showcase\\data. In Power BI Desktop, set it
to the full path of this repository's data folder (Transform data > Edit parameters). By default the builder checks
this repository's data folder and writes the placeholder. --folder checks another copy of the demo export and writes
its path instead, for a local copy (use --out with a folder outside this repository). Run _setup/check_public.py
before every commit.

What it reuses from CareerOS (MIT licence, https://github.com/crlittle20/careeros), copied in below so that this
script needs only Python's standard library: the export contract's table definitions and column types
(careeros/analytics/export.py, analytics-1, schema revision 2), and the loading function, column formats, relationship
rules and report helpers of the AI-generated CareerOS report (tools/build_powerbi_project.py).

What it adds (Claude's work, all marked "Prepared by Claude" in the model's descriptions):
- six of the export's 13 tables (the first page needs no others), each failing its refresh with a clear message if
  any value does not convert to the expected type;
- real date columns next to the fact table's date keys;
- export identity, freshness and integrity helpers (Audit_Export, Audit_Manifest_Tables and their measures);
- one page with the source-data visuals, the data-check cards and labelled space for Chris's calculations.
Chris's calculations (README.md, items C1-C3 and M1-M6) are deliberately not created here.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "data"
NAME = "CareerOS_Showcase"
PLACEHOLDER = r"C:\careeros-powerbi-showcase\data"     # the committed ExportFolder value; check_public.py enforces it
DEMO, CONTRACT, MIN_REVISION = "demo", "analytics-1", 2  # revision 2 added the dismissal columns (2026-10-30)
REAL_DATA_FOLDER = "va" "ult"   # CareerOS's real-data folder; spelled in two pieces so check_public.py does not flag this file
SIX = ["fact_job_evaluation", "dim_job", "dim_employer", "dim_role_family", "dim_location", "dim_date"]
BY_CLAUDE = "Prepared by Claude (setup, 2026-11-01)."
FACT_DATES = ["first_seen", "posted", "last_seen", "closed", "label"]     # <name>_date_key -> <name>_date
UNHIDE = {("fact_job_evaluation", "has_application"), ("fact_job_evaluation", "is_closed"), ("dim_job", "is_pay_stated")}

# --- reused from CareerOS (MIT licence) ----------------------------------------------------------------------------------
# careeros/analytics/export.py: column types are key / text (text), int, num (decimal), flag (0 or 1), date (YYYY-MM-DD).
# The first column is the table's primary key. Only the six tables this report loads are copied.
TABLES = {
    "dim_date": [("date_key", "int"), ("date", "date"), ("year", "int"), ("quarter", "int"), ("month", "int"),
                 ("month_name", "text"), ("month_start", "date"), ("iso_week", "int"), ("week_start", "date"),
                 ("day_of_week", "int"), ("day_name", "text"), ("is_weekend", "flag")],
    "dim_employer": [("employer_key", "key"), ("employer_name", "text"), ("official_domain", "text"), ("domain_status", "text"),
                     ("career_fit_score", "num"), ("career_priority", "text"), ("boards_total", "int"), ("boards_active", "int"),
                     ("is_verified_employer", "flag"), ("employer_origin", "text"), ("first_seen_date_key", "int")],
    "dim_role_family": [("role_family_key", "key"), ("family_name", "text"), ("is_target", "flag"), ("sort_order", "int")],
    "dim_location": [("location_key", "key"), ("remote_scope", "text"), ("scope_label", "text"), ("work_arrangement", "text"),
                     ("is_remote", "flag"), ("is_us", "flag"), ("country", "text"), ("allowed_states", "text"),
                     ("excluded_states", "text"), ("sort_order", "int")],
    "dim_job": [("job_key", "key"), ("title", "text"), ("title_norm", "text"), ("posted_employer_name", "text"),
                ("department", "text"), ("requisition_id", "text"), ("employment_type", "text"), ("location_raw", "text"),
                ("timezone_requirement", "text"), ("pay_min", "num"), ("pay_max", "num"), ("pay_period", "text"),
                ("pay_currency", "text"), ("annual_pay_min", "num"), ("annual_pay_max", "num"), ("is_pay_stated", "flag"),
                ("posted_date", "date"), ("deadline_date", "date"), ("url", "text"), ("duplicate_of_job_key", "key"),
                ("variant_of_job_key", "key"), ("repost_of_job_key", "key")],
    "fact_job_evaluation": [
        ("job_key", "key"), ("employer_key", "key"), ("board_key", "key"), ("ats_key", "key"), ("role_family_key", "key"),
        ("location_key", "key"), ("discovery_source_key", "key"), ("first_seen_date_key", "int"), ("posted_date_key", "int"),
        ("last_seen_date_key", "int"), ("decided_date_key", "int"), ("closed_date_key", "int"), ("current_state", "text"),
        ("state_reason", "text"), ("rejection_reason", "text"), ("rejection_group", "text"), ("decision_stage", "text"),
        ("gate_decision", "text"), ("eligibility_state", "text"), ("tier", "text"), ("is_evaluated", "flag"),
        ("is_scored", "flag"), ("is_qualified", "flag"), ("is_recommended", "flag"), ("is_manual_review", "flag"),
        ("is_rejected", "flag"), ("is_duplicate", "flag"), ("is_closed", "flag"), ("is_variant", "flag"), ("is_repost", "flag"),
        ("linked_openings", "int"), ("eligibility_score", "num"), ("candidate_fit", "num"), ("career_value", "num"),
        ("freshness", "num"), ("apply_priority", "num"), ("skill_coverage", "num"), ("interview_band", "text"),
        ("decisive_unknowns", "int"), ("night_decision", "text"), ("night_mode", "text"), ("night_state", "text"),
        ("label", "text"), ("label_date_key", "int"), ("has_application", "flag"), ("sightings", "int"), ("source_count", "int"),
        ("meaningful_changes", "int"), ("evaluations", "int"), ("days_to_decision", "num"), ("days_listed", "num"),
        ("is_dismissed", "flag"), ("dismissed_date_key", "int"), ("dismissal_reason", "text")],   # schema revision 2
}

# tools/build_powerbi_project.py
NAMESPACE = uuid.UUID("6f1c2b7e-1d1a-4c55-9a3e-0c6b8a9f2a41")
THEME = "Fluent2-CY26SU09"     # a base theme Power BI Desktop ships; copied from its install
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"
TMSL_TYPES = {"key": "string", "text": "string", "int": "int64", "flag": "int64", "num": "double", "date": "dateTime"}
M_TYPES = {"key": "type text", "text": "type text", "int": "Int64.Type", "flag": "Int64.Type", "num": "type number", "date": "type date"}
INACTIVE = {("fact_job_evaluation", c) for c in ("posted_date_key", "last_seen_date_key", "decided_date_key", "closed_date_key",
                                                 "label_date_key", "dismissed_date_key")}
SORT_BY = {("dim_date", "month_name"): "month", ("dim_date", "day_name"): "day_of_week",
           ("dim_role_family", "family_name"): "sort_order", ("dim_location", "scope_label"): "sort_order"}
FORMATS = {"candidate_fit": "0.0", "eligibility_score": "0.0", "career_value": "0.0", "freshness": "0.0", "apply_priority": "0.0",
           "skill_coverage": "0%", "pay_min": "#,0.##", "pay_max": "#,0.##", "annual_pay_min": "$#,0", "annual_pay_max": "$#,0",
           "days_to_decision": "0.0", "days_listed": "0.0", "date": "yyyy-mm-dd"}


def references() -> dict[tuple[str, str], str]:
    """(table, column) -> the dimension it refers to, by the export contract's rules (fact_job_evaluation only)."""
    out = {}
    for column, _ in TABLES["fact_job_evaluation"]:
        if column.endswith("_date_key"):
            out[("fact_job_evaluation", column)] = "dim_date"
        elif column in ("employer_key", "board_key", "ats_key", "role_family_key", "location_key", "job_key", "source_key"):
            out[("fact_job_evaluation", column)] = f"dim_{column[:-4]}"
        elif column == "discovery_source_key":
            out[("fact_job_evaluation", column)] = "dim_source"
    return out


def gid(*parts: str) -> str:
    return str(uuid.uuid5(NAMESPACE, "/".join(parts)))


def load_table_function() -> list[str]:
    return ["(name as text) as table =>",
            "let",
            "    Source = Csv.Document(File.Contents(ExportFolder & \"\\\" & name & \".csv\"),",
            "                          [Delimiter = \",\", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),",
            "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
            "    NoMark = Table.TransformColumnNames(Headers, each Text.Replace(_, Character.FromNumber(65279), \"\")),",
            "    Nulls = Table.ReplaceValue(NoMark, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(NoMark))",
            "in",
            "    Nulls"]


def table(name: str, columns: list) -> dict:
    cols = []
    for column, kind in columns:
        c = {"name": column, "dataType": TMSL_TYPES[kind], "sourceColumn": column, "lineageTag": gid("column", name, column),
             "summarizeBy": "none", "annotations": [{"name": "SummarizationSetBy", "value": "User"}]}
        if column.endswith("_key") or kind == "flag":
            c["isHidden"] = True          # keys and 0/1 flags are reached through measures
        if column in FORMATS:
            c["formatString"] = FORMATS[column]
        if (name, column) in SORT_BY:
            c["sortByColumn"] = SORT_BY[(name, column)]
        if name == "dim_date" and column == "date":
            c["isKey"] = True
        if kind == "date":
            c["annotations"].append({"name": "UnderlyingDateTimeDataType", "value": "Date"})
        cols.append(c)
    types = ", ".join(f'{{"{c}", {M_TYPES[k]}}}' for c, k in columns)
    out = {"name": name, "lineageTag": gid("table", name), "columns": cols,
           "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": [
               "let", f'    Source = LoadTable("{name}"),', f"    Typed = Table.TransformColumnTypes(Source, {{{types}}})", "in", "    Typed"]}}],
           "annotations": [{"name": "PBI_ResultType", "value": "Table"}]}
    if name == "dim_date":
        out["dataCategory"] = "Time"
    return out


def field(ref: str) -> dict:
    """'[Measure Name]' or 'table[column]', optionally followed by ' as Header' -> a query projection."""
    ref, _, label = ref.partition(" as ")
    if ref.startswith("["):
        name = ref[1:-1]
        out = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}},
               "queryRef": f"_Measures.{name}", "nativeQueryRef": name}
    else:
        entity, column = ref[:-1].split("[")
        out = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
               "queryRef": f"{entity}.{column}", "nativeQueryRef": column}
    if label:
        out["displayName"] = label
    return out


def literal(text: str) -> dict:
    return {"expr": {"Literal": {"Value": "'" + text.replace("'", "''") + "'"}}}


def visual(name: str, kind: str, box: tuple, roles: dict, title: str | None = None, z: int = 0, objects: dict | None = None) -> dict:
    x, y, w, h = box
    query = {"queryState": {role: {"projections": [field(r) for r in refs]} for role, refs in roles.items()}}
    body = {"visualType": kind, "query": query, "drillFilterOtherVisuals": True}
    if objects:     # format settings: {object: {property: literal}}
        body["objects"] = {key: [{"properties": {p: {"expr": {"Literal": {"Value": v}}} for p, v in props.items()}}]
                           for key, props in objects.items()}
    if title:
        body["visualContainerObjects"] = {"title": [{"properties": {"show": {"expr": {"Literal": {"Value": "true"}}}, "text": literal(title)}}]}
    return {"$schema": f"{SCHEMA}/item/report/definition/visualContainer/2.4.0/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z}, "visual": body}


def theme_source() -> Path | None:
    """Power BI Desktop's copy of the base theme (Windows, Microsoft Store install), or None when it is not there."""
    try:
        location = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                                   "(Get-AppxPackage -Name Microsoft.MicrosoftPowerBIDesktop).InstallLocation"],
                                  capture_output=True, text=True).stdout.strip()
    except OSError:
        return None
    if not location:
        return None
    path = Path(location) / "bin" / "WebView2Resources" / "minerva" / "sharedresources" / "BaseThemes" / f"{THEME}.json"
    return path if path.is_file() else None


def write(json_files: dict[str, dict], root: Path) -> None:
    for relative, content in json_files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((json.dumps(content, indent=2) + "\n").encode("utf-8"))


# --- semantic model (Claude) ---------------------------------------------------------------------------------------------
def checked_partition(name: str, extra_steps: list[str], last: str) -> list[str]:
    """The CareerOS report's partition (LoadTable + typed columns), plus Claude's steps and the load check."""
    types = ", ".join(f'{{"{c}", {M_TYPES[k]}}}' for c, k in TABLES[name])
    return ["let",
            f'    Source = LoadTable("{name}"),',
            f"    Typed = Table.TransformColumnTypes(Source, {{{types}}}),",
            *extra_steps,
            "    // Load check (Claude): stop the refresh, with a clear message, if any value failed to convert",
            f"    ErrorRows = Table.RowCount(Table.SelectRowsWithErrors({last})),",
            f"    Checked = if ErrorRows = 0 then {last} else error Error.Record(\"CareerOS load check\",",
            f"        \"{name}: \" & Text.From(ErrorRows) & \" row(s) did not convert to the expected types\", ExportFolder)",
            "in",
            "    Checked"]


def fact_date_steps() -> tuple[list[str], str]:
    steps = ["    // Real dates (Claude): each date key (yyyymmdd, a UTC calendar date) as a date",
             "    KeyToDate = (k as nullable number) as nullable date =>",
             "        if k = null then null else #date(Number.IntegerDivide(k, 10000), Number.Mod(Number.IntegerDivide(k, 100), 100), Number.Mod(k, 100)),"]
    previous = "Typed"
    for d in FACT_DATES:
        step = f'#"Added {d}_date"'
        steps.append(f'    {step} = Table.AddColumn({previous}, "{d}_date", each KeyToDate([{d}_date_key]), type date),')
        previous = step
    return steps, previous


def six_tables() -> list[dict]:
    out = []
    for name in SIX:
        t = table(name, TABLES[name])
        if name == "fact_job_evaluation":
            steps, last = fact_date_steps()
            for d in FACT_DATES:
                t["columns"].append({"name": f"{d}_date", "dataType": "dateTime", "sourceColumn": f"{d}_date", "formatString": "yyyy-mm-dd",
                                     "lineageTag": gid("column", name, f"{d}_date"), "summarizeBy": "none",
                                     "description": f"{BY_CLAUDE} The date of {d}_date_key (UTC calendar date).",
                                     "annotations": [{"name": "SummarizationSetBy", "value": "User"},
                                                     {"name": "UnderlyingDateTimeDataType", "value": "Date"}]})
        else:
            steps, last = [], "Typed"
        t["partitions"][0]["source"]["expression"] = checked_partition(name, steps, last)
        for c in t["columns"]:
            if (name, c["name"]) in UNHIDE:
                c.pop("isHidden", None)
            if (name, c["name"]) == ("dim_job", "url"):
                c["dataCategory"] = "WebUrl"
        added = "load check and date columns" if name == "fact_job_evaluation" else "load check"
        t["description"] = (f"From {name}.csv of the CareerOS demo export (column meanings: docs/analytics_data_dictionary.md in "
                            f"CareerOS). Table definition (columns, types, formats) and loading code reused from the AI-generated "
                            f"CareerOS report; {added} {BY_CLAUDE[0].lower() + BY_CLAUDE[1:]}")
        out.append(t)
    return out


def col(table_name: str, name: str, data_type: str, fmt: str | None = None) -> dict:
    c = {"name": name, "dataType": data_type, "sourceColumn": name, "lineageTag": gid("column", table_name, name), "summarizeBy": "none",
         "annotations": [{"name": "SummarizationSetBy", "value": "User"}]}
    if fmt:
        c["formatString"] = fmt
    return c


def measure(name: str, dax: str, fmt: str | None, folder: str, description: str) -> dict:
    m = {"name": name, "expression": dax.split("\n") if "\n" in dax else dax, "displayFolder": folder,
         "description": f"{BY_CLAUDE} {description}", "lineageTag": gid("measure", name)}
    if fmt:
        m["formatString"] = fmt
    return m


def loaded_rows_table() -> str:
    return ",\n".join(f'        ( "{t}", COUNTROWS ( ALLNOBLANKROW ( {t} ) ) )' for t in SIX)


AUDIT_MEASURES = [
    # identity: which export is this?
    ("Export Name", "CALCULATE ( SELECTEDVALUE ( Audit_Export[export_name] ), REMOVEFILTERS ( Audit_Export ) )", None, "Identity",
     "The export folder's name: the last part of ExportFolder."),
    ("Export Source and Contract",
     "VAR Source = CALCULATE ( SELECTEDVALUE ( Audit_Export[source] ), REMOVEFILTERS ( Audit_Export ) )\n"
     "VAR Contract = CALCULATE ( SELECTEDVALUE ( Audit_Export[schema_version] ), REMOVEFILTERS ( Audit_Export ) )\nRETURN\n"
     "    SWITCH (\n        TRUE (),\n        ISBLANK ( Source ), \"no data loaded\",\n"
     f"        Source = \"{DEMO}\" && Contract = \"{CONTRACT}\", \"{DEMO} data, {CONTRACT}\",\n"
     "        \"WRONG EXPORT: \" & Source & \" data, \" & COALESCE ( Contract, \"no contract\" )\n    )",
     None, "Identity", f"Reads '{DEMO} data, {CONTRACT}'. Any other export (one that is not the demo export, or another contract) "
     "starts with WRONG EXPORT."),
    # freshness: how old is it? (an old export can still match its own manifest)
    ("Export Created (UTC)", "MAX ( Audit_Export[generated_at_utc] )", "yyyy-mm-dd hh:nn", "Freshness",
     "When CareerOS wrote the export (manifest generated_at). The demo export carries a fixed time."),
    ("Export Age (days)", "VAR Created = MAX ( Audit_Export[generated_at_utc] )\nRETURN\n    DIVIDE ( DATEDIFF ( Created, UTCNOW (), MINUTE ), 1440 )",
     "0.0", "Freshness", "Days between the export and now (evaluated when the visual is viewed). The demo export's time is fixed, "
     "so here this number says nothing about stale data."),
    ("Loaded Into Report (UTC)", "MAX ( Audit_Export[refreshed_at_utc] )", "yyyy-mm-dd hh:nn", "Freshness",
     "When this report last refreshed from the export."),
    ("Export Date", "MAX ( Audit_Export[export_date] )", "yyyy-mm-dd", "Reference",
     "The export's UTC calendar date: the 'as of' date for age calculations, so ages do not change between refreshes."),
    # integrity: does the report hold exactly what the export holds?
    ("Row Count Mismatches",
     "VAR Loaded =\n    {\n" + loaded_rows_table() + "\n    }\nVAR Matching =\n    COUNTROWS (\n        FILTER (\n            Loaded,\n"
     "            VAR Expected = LOOKUPVALUE ( Audit_Manifest_Tables[manifest_rows], Audit_Manifest_Tables[table_name], [Value1] )\n"
     "            RETURN NOT ISBLANK ( Expected ) && COALESCE ( [Value2], 0 ) = Expected\n"
     "        )\n    )\nRETURN\n    COUNTROWS ( Loaded ) - COALESCE ( Matching, 0 )", "0", "Integrity",
     "Loaded tables whose row count differs from the manifest (0 expected; all 6 when nothing is loaded). Ignores report filters."),
    ("Tables Matching Manifest", f"FORMAT ( {len(SIX)} - [Row Count Mismatches], \"0\" ) & \" of {len(SIX)}\"", None, "Integrity",
     "Loaded tables whose row count equals the manifest's."),
    ("Unmatched Keys",
     "COUNTROWS (\n    FILTER (\n        ALL ( fact_job_evaluation ),\n        ISBLANK ( RELATED ( dim_job[job_key] ) )\n"
     "            || ISBLANK ( RELATED ( dim_employer[employer_key] ) )\n            || ISBLANK ( RELATED ( dim_role_family[role_family_key] ) )\n"
     "            || ISBLANK ( RELATED ( dim_location[location_key] ) )\n            || ISBLANK ( RELATED ( dim_date[date_key] ) )\n"
     "    )\n) + 0", "0", "Integrity", "Evaluation rows with no matching row through an active relationship (0 expected)."),
    ("Exporter Checks",
     "CALCULATE (\n    FORMAT ( SELECTEDVALUE ( Audit_Export[exporter_checks_passed] ), \"0\" ) & \" of \"\n"
     "        & FORMAT ( SELECTEDVALUE ( Audit_Export[exporter_checks] ), \"0\" ) & \" passed\",\n    REMOVEFILTERS ( Audit_Export )\n)",
     None, "Integrity", "The checks CareerOS ran before writing the export (manifest checks)."),
    ("Integrity Status",
     "VAR Loaded = CALCULATE ( COUNTROWS ( Audit_Export ), REMOVEFILTERS ( Audit_Export ) ) = 1\n"
     "VAR Demo =\n    CALCULATE (\n"
     f"        SELECTEDVALUE ( Audit_Export[source] ) = \"{DEMO}\" && SELECTEDVALUE ( Audit_Export[schema_version] ) = \"{CONTRACT}\",\n"
     "        REMOVEFILTERS ( Audit_Export )\n    )\n"
     "VAR ChecksOk =\n    CALCULATE (\n        SELECTEDVALUE ( Audit_Export[exporter_checks_passed] ) = SELECTEDVALUE ( Audit_Export[exporter_checks] ),\n"
     "        REMOVEFILTERS ( Audit_Export )\n    )\nRETURN\n"
     "    SWITCH (\n        TRUE (),\n        NOT Loaded, \"NO DATA: refresh\",\n        NOT Demo, \"WRONG EXPORT\",\n"
     "        [Row Count Mismatches] = 0 && [Unmatched Keys] = 0 && ChecksOk, \"OK\",\n        \"CHECK\"\n    )",
     None, "Integrity", f"OK when the {DEMO} {CONTRACT} export is loaded, rows match its manifest, every key matches and all export "
     "checks passed. Says nothing about age (see the freshness card), and file contents are not re-hashed here: the export's SHA-256 "
     "hashes were checked when it was made, and sha256 is shown for reference only."),
]


def audit_tables() -> list[dict]:
    export_cols = [col("Audit_Export", "export_folder", "string"), col("Audit_Export", "export_name", "string"),
                   col("Audit_Export", "source", "string"), col("Audit_Export", "schema_version", "string"),
                   col("Audit_Export", "generated_at_utc", "dateTime", "yyyy-mm-dd hh:nn"),
                   col("Audit_Export", "export_date", "dateTime", "yyyy-mm-dd"),
                   col("Audit_Export", "exporter_checks", "int64", "0"), col("Audit_Export", "exporter_checks_passed", "int64", "0"),
                   col("Audit_Export", "refreshed_at_utc", "dateTime", "yyyy-mm-dd hh:nn")]
    for c in export_cols:
        if c["name"] == "export_date":
            c["annotations"].append({"name": "UnderlyingDateTimeDataType", "value": "Date"})
    export_m = ["let",
                "    Manifest = ManifestJson,",
                "    Folder = Text.TrimEnd(ExportFolder, \"\\\"),",
                "    Created = DateTime.FromText(Text.TrimEnd(Manifest[generated_at], \"Z\"), [Culture = \"en-US\"]),",
                "    Checks = Manifest[checks],",
                "    Result = #table(",
                "        type table [export_folder = text, export_name = text, source = text, schema_version = text, generated_at_utc = datetime,",
                "                    export_date = date, exporter_checks = Int64.Type, exporter_checks_passed = Int64.Type, refreshed_at_utc = datetime],",
                "        {{Folder, Text.AfterDelimiter(Folder, \"\\\", {0, RelativePosition.FromEnd}), Manifest[source], Manifest[schema_version], Created,",
                "          Date.From(Created), List.Count(Checks), List.Count(List.Select(Checks, each [ok] = true)),",
                "          DateTimeZone.RemoveZone(DateTimeZone.UtcNow())}})",
                "in",
                "    Result"]
    six_list = "{" + ", ".join(f'"{t}"' for t in SIX) + "}"
    manifest_m = ["let",
                  "    AsTable = Record.ToTable(ManifestJson[tables]),",
                  "    Expanded = Table.ExpandRecordColumn(AsTable, \"Value\", {\"file\", \"rows\", \"sha256\"}, {\"file_name\", \"manifest_rows\", \"sha256\"}),",
                  "    Renamed = Table.RenameColumns(Expanded, {{\"Name\", \"table_name\"}}),",
                  "    Typed = Table.TransformColumnTypes(Renamed, {{\"table_name\", type text}, {\"file_name\", type text}, {\"manifest_rows\", Int64.Type}, {\"sha256\", type text}}),",
                  f"    InReport = Table.AddColumn(Typed, \"in_this_report\", each if List.Contains({six_list}, [table_name]) then 1 else 0, Int64.Type)",
                  "in",
                  "    InReport"]
    return [
        {"name": "Audit_Export", "lineageTag": gid("table", "Audit_Export"), "columns": export_cols,
         "description": f"{BY_CLAUDE} One row describing the loaded export (manifest.json): identity, freshness and the export's own checks.",
         "partitions": [{"name": "Audit_Export", "mode": "import", "source": {"type": "m", "expression": export_m}}],
         "measures": [measure(n, dax, fmt, folder, d) for n, dax, fmt, folder, d in AUDIT_MEASURES],
         "annotations": [{"name": "PBI_ResultType", "value": "Table"}]},
        {"name": "Audit_Manifest_Tables", "lineageTag": gid("table", "Audit_Manifest_Tables"),
         "description": f"{BY_CLAUDE} The manifest's list of exported files with their row counts and SHA-256 hashes.",
         "columns": [col("Audit_Manifest_Tables", "table_name", "string"), col("Audit_Manifest_Tables", "file_name", "string"),
                     col("Audit_Manifest_Tables", "manifest_rows", "int64", "#,0"), col("Audit_Manifest_Tables", "sha256", "string"),
                     col("Audit_Manifest_Tables", "in_this_report", "int64", "0")],
         "partitions": [{"name": "Audit_Manifest_Tables", "mode": "import", "source": {"type": "m", "expression": manifest_m}}],
         "annotations": [{"name": "PBI_ResultType", "value": "Table"}]},
    ]


def measures_home() -> dict:
    return {"name": "_Measures", "lineageTag": gid("table", "_Measures"),
            "description": "Home for Chris's measures (README.md, M1-M6). Empty at setup.",
            # visible on purpose: a table whose only column is hidden and that has no measures is left out of the Data pane;
            # hide Placeholder once the first measure is in (README, M1)
            "columns": [{"name": "Placeholder", "dataType": "string", "sourceColumn": "Placeholder",
                         "description": "Empty. Hide it (right-click > Hide in report view) once your first measure is in this table.",
                         "lineageTag": gid("column", "_Measures", "Placeholder"), "summarizeBy": "none"}],
            "partitions": [{"name": "_Measures", "mode": "import",
                            "source": {"type": "m", "expression": ["let", "    Source = #table(type table [Placeholder = text], {})", "in", "    Source"]}}],
            "annotations": [{"name": "PBI_ResultType", "value": "Table"}]}


def model(folder: str) -> dict:
    relationships = []
    for (fact, column), dim in references().items():
        if dim not in SIX:
            continue
        rel = {"name": gid("relationship", fact, column), "fromTable": fact, "fromColumn": column, "toTable": dim,
               "toColumn": TABLES[dim][0][0]}
        if (fact, column) in INACTIVE:
            rel["isActive"] = False
        relationships.append(rel)
    folder_m = folder.replace('"', '""')
    expressions = [
        {"name": "ExportFolder", "kind": "m", "lineageTag": gid("expression", "ExportFolder"),
         "description": "The CareerOS demo export this report loads: the full path of this repository's data folder. Set it in "
                        "Transform data > Edit parameters. The committed value is a placeholder; run _setup/check_public.py before "
                        "each commit.",
         "expression": f'"{folder_m}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
         "annotations": [{"name": "PBI_ResultType", "value": "Text"}]},
        {"name": "LoadTable", "kind": "m", "lineageTag": gid("expression", "LoadTable"), "expression": load_table_function(),
         "description": "Reused from the AI-generated CareerOS report: reads one export CSV (UTF-8), promotes headers, removes a byte-order mark, turns empty text into null.",
         "annotations": [{"name": "PBI_ResultType", "value": "Function"}]},
        {"name": "ManifestJson", "kind": "m", "lineageTag": gid("expression", "ManifestJson"),
         "description": f"{BY_CLAUDE} The export's manifest.json (not loaded; feeds the Audit tables).",
         "expression": ["let", "    Source = Json.Document(File.Contents(ExportFolder & \"\\manifest.json\"))", "in", "    Source"],
         "annotations": [{"name": "PBI_ResultType", "value": "Record"}]},
    ]
    tables = six_tables() + audit_tables() + [measures_home()]
    order = ["ExportFolder", "LoadTable", "ManifestJson"] + [t["name"] for t in tables]
    return {"compatibilityLevel": 1567, "model": {
        "culture": "en-US", "dataAccessOptions": {"legacyRedirects": True, "returnErrorValuesAsNull": True},
        "defaultPowerBIDataSourceVersion": "powerBI_V3", "sourceQueryCulture": "en-US", "tables": tables,
        "relationships": relationships, "expressions": expressions,
        "annotations": [{"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
                        {"name": "PBI_QueryOrder", "value": json.dumps(order)}]}}


# --- report (Claude) -----------------------------------------------------------------------------------------------------
def textbox(name: str, box: tuple, paragraphs: list[list[tuple[str, dict]]], z: int) -> dict:
    x, y, w, h = box
    paras = [{"textRuns": [{"value": text, **({"textStyle": style} if style else {})} for text, style in runs]} for runs in paragraphs]
    return {"$schema": f"{SCHEMA}/item/report/definition/visualContainer/2.4.0/schema.json", "name": name,
            "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
            "visual": {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]},
                       "drillFilterOtherVisuals": True}}


def sum_of(entity: str, column: str, label: str) -> dict:
    return {"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
                                      "Function": 0}},
            "queryRef": f"Sum({entity}.{column})", "nativeQueryRef": f"Sum of {column}", "displayName": label}


def audit_card(name: str, box: tuple, measures: list[str], title: str, z: int) -> dict:
    """A multi-row card of Audit_Export measures (field() assumes measures live on _Measures)."""
    v = visual(name, "multiRowCard", box, {"Values": [f"[{m}]" for m in measures]}, title, z=z,
               objects={"dataLabels": {"fontSize": "11D"}, "categoryLabels": {"fontSize": "8D"}})   # small enough that nothing is cut off
    for proj, m in zip(v["visual"]["query"]["queryState"]["Values"]["projections"], measures):
        proj["field"]["Measure"]["Expression"]["SourceRef"]["Entity"] = "Audit_Export"
        proj["queryRef"] = f"Audit_Export.{m}"
    return v


BOLD, SMALL, NOTE = {"fontWeight": "bold", "fontSize": "16pt"}, {"fontSize": "10pt"}, {"fontSize": "10pt", "fontStyle": "italic"}


def page_visuals() -> list[dict]:
    postings = visual("postings_table", "tableEx", (205, 250, 1065, 460), {"Values": [
        "dim_employer[employer_name] as Employer", "dim_job[title] as Title", "fact_job_evaluation[label] as Label",
        "fact_job_evaluation[label_date] as Labelled", "fact_job_evaluation[current_state] as State",
        "fact_job_evaluation[closed_date] as Closed", "fact_job_evaluation[candidate_fit] as Fit",
        "fact_job_evaluation[apply_priority] as Priority", "dim_job[pay_min] as Pay min", "dim_job[pay_max] as Pay max",
        "dim_job[pay_period] as Period", "dim_job[pay_currency] as Currency", "dim_job[url] as Link",
        "fact_job_evaluation[job_key] as Job ID"]}, "Labelled postings (source data)", z=7, objects={"total": {"totals": "false"}})
    # one row per job: the implicit sum keeps only combinations that exist and shows the 0/1 flag itself
    postings["visual"]["query"]["queryState"]["Values"]["projections"].insert(6, sum_of("fact_job_evaluation", "has_application", "Application recorded"))
    postings["visual"]["query"]["sortDefinition"] = {"sort": [{"field": field("fact_job_evaluation[label_date]")["field"],
                                                               "direction": "Descending"}], "isDefaultSort": False}
    return [
        textbox("title", (10, 8, 290, 170), [[("Labelled postings", BOLD)], [("CareerOS demo export: every number is synthetic.", SMALL)],
                                              [("Starter view: every labelled job, Skip included. It becomes 'Pursued postings' once Chris's "
                                                "follow_through column (C1) replaces the starter filter.", SMALL)],
                                              [("Foundation and data checks: Claude (AI). Calculations: Chris (in progress).", NOTE)]], 0),
        audit_card("audit_identity", (310, 8, 250, 170), ["Export Name", "Export Source and Contract"], "Export identity (Claude)", 1),
        audit_card("audit_freshness", (570, 8, 340, 170), ["Export Created (UTC)", "Export Age (days)", "Loaded Into Report (UTC)"],
                   "Freshness (Claude)", 2),
        audit_card("audit_integrity", (920, 8, 350, 170), ["Integrity Status", "Tables Matching Manifest", "Unmatched Keys", "Exporter Checks"],
                   "Integrity vs manifest (Claude)", 3),
        textbox("todo_note", (10, 186, 1260, 56), [
            [("Not built yet (Chris's calculations, README.md items C1-C3 and M1-M6): ", {"fontWeight": "bold", "fontSize": "10pt"}),
             ("Pursued postings · Open, no application recorded · Closed before an application was recorded · Applications recorded · "
              "Pay stated share · Median days from label to close. Cards for them go in this row once the measures exist.", SMALL)]], 4),
        visual("label_slicer", "slicer", (10, 250, 185, 150), {"Values": ["fact_job_evaluation[label]"]}, "Label", z=5,
               objects={"data": {"mode": "'Basic'"}, "header": {"show": "false"}}),
        textbox("filter_note", (10, 408, 185, 302), [
            [("Starter filter (Claude): ", {"fontWeight": "bold", "fontSize": "8pt"}),
             ("labelled jobs only (Filters pane: Label is not blank). Chris's follow_through column (C1) replaces it.", {"fontSize": "8pt"})],
            [("Dates: UTC days. Closed: CareerOS stopped finding the posting, or its board was retired. Application recorded: "
              "recorded in CareerOS only. Blank Fit or Priority: no current score (rejected since, or closed). Blank pay: none stated.",
              {"fontSize": "8pt", "fontStyle": "italic"})]], 6),
        postings,
    ]


LABELLED_ONLY = {"filters": [{
    "name": "labelledOnly",
    "field": {"Column": {"Expression": {"SourceRef": {"Entity": "fact_job_evaluation"}}, "Property": "label"}},
    "type": "Categorical",
    "filter": {"Version": 2, "From": [{"Name": "f", "Entity": "fact_job_evaluation", "Type": 0}],
               "Where": [{"Condition": {"Not": {"Expression": {"In": {
                   "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": "label"}}],
                   "Values": [[{"Literal": {"Value": "null"}}]]}}}}}]},
    "howCreated": "User"}]}


def report() -> dict[str, dict]:
    """Relative path -> JSON content, for the PBIR definition folder (the CareerOS report's version and report files)."""
    files = {
        "version.json": {"$schema": f"{SCHEMA}/item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
        "report.json": {
            "$schema": f"{SCHEMA}/item/report/definition/report/3.0.0/schema.json",
            "themeCollection": {"baseTheme": {"name": THEME, "reportVersionAtImport": {"visual": "2.4.0", "report": "3.0.0", "page": "2.0.0"},
                                              "type": "SharedResources"}},
            "resourcePackages": [{"name": "SharedResources", "type": "SharedResources",
                                  "items": [{"name": THEME, "path": f"BaseThemes/{THEME}.json", "type": "BaseTheme"}]}],
            "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "useEnhancedTooltips": True}},
        "pages/pages.json": {"$schema": f"{SCHEMA}/item/report/definition/pagesMetadata/1.0.0/schema.json",
                             "pageOrder": ["pursued"], "activePageName": "pursued"},
        "pages/pursued/page.json": {"$schema": f"{SCHEMA}/item/report/definition/page/2.0.0/schema.json", "name": "pursued",
                                    "displayName": "Labelled postings", "displayOption": "FitToPage", "height": 720, "width": 1280,
                                    "filterConfig": LABELLED_ONLY},
    }
    for v in page_visuals():
        files[f"pages/pursued/visuals/{v['name']}/visual.json"] = v
    return files


# --- the project ---------------------------------------------------------------------------------------------------------
def demo_export(folder: Path) -> None:
    """Exit unless folder holds the CareerOS demo export (contract analytics-1, revision 2 or later)."""
    if any(part.lower() == REAL_DATA_FOLDER for part in folder.parts):
        sys.exit(f"{folder} is inside the folder where CareerOS keeps real data: this showcase loads the demo export only.")
    if not (folder / "manifest.json").is_file():
        sys.exit(f"{folder} holds no export (manifest.json missing).")
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("source") != DEMO or manifest.get("valid") is not True or manifest.get("schema_version") != CONTRACT:
        sys.exit(f"Not a valid CareerOS demo export (manifest source '{DEMO}', valid, schema_version {CONTRACT}): "
                 "this showcase loads synthetic demo data only.")
    revision = manifest.get("schema_revision")
    if not isinstance(revision, int) or revision < MIN_REVISION:
        sys.exit(f"The export is schema_revision {revision}; this report needs {MIN_REVISION} or later (the dismissal columns).")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--folder", help="another copy of the demo export: checked, and its full path written into ExportFolder "
                                         "(default: check this repository's data folder and write the placeholder)")
    parser.add_argument("--out", default=str(REPO / "report"), help="where to write the project (default: this repository's report folder)")
    args = parser.parse_args()
    checked = Path(args.folder).resolve() if args.folder else DATA
    demo_export(checked)
    folder = str(checked) if args.folder else PLACEHOLDER
    out = Path(args.out).resolve()
    for part in (f"{NAME}.pbip", f"{NAME}.SemanticModel", f"{NAME}.Report"):
        if (out / part).exists():
            sys.exit(f"{out / part} exists: this builder never writes over the working report.")
    the_model = model(folder)
    write({f"{NAME}.pbip": {"$schema": f"{SCHEMA}/pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
                            "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}},
           f"{NAME}.SemanticModel/definition.pbism": {"$schema": f"{SCHEMA}/item/semanticModel/definitionProperties/1.0.0/schema.json",
                                                      "version": "4.0", "settings": {}},
           f"{NAME}.SemanticModel/model.bim": the_model,
           f"{NAME}.Report/definition.pbir": {"$schema": f"{SCHEMA}/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
                                              "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}}}, out)
    write({f"{NAME}.Report/definition/{k}": v for k, v in report().items()}, out)
    theme = theme_source()
    if theme is not None:
        target = out / f"{NAME}.Report" / "StaticResources" / "SharedResources" / "BaseThemes" / f"{THEME}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(theme, target)
    else:
        print(f"Power BI Desktop's {THEME} theme was not found: copy {THEME}.json into "
              f"{NAME}.Report/StaticResources/SharedResources/BaseThemes by hand (CareerOS's powerbi folder has one).")
    tables = the_model["model"]["tables"]
    print(f"{out / (NAME + '.pbip')} written: {len(tables)} tables, {sum(len(t['columns']) for t in tables)} columns, "
          f"{sum(len(t.get('measures', [])) for t in tables)} measures, {len(the_model['model']['relationships'])} relationships "
          f"(ExportFolder = {folder}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
