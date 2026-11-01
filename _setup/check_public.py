"""Check that nothing private is about to be committed to this public repository.

    python _setup/check_public.py          # exit 0 when clean; exit 1 and name the files otherwise
    python _setup/check_public.py --fix    # first set ExportFolder back to the placeholder in report/**/model.bim

Prepared by Claude (AI), 2026-11-01, for Chris to run before every commit. Power BI Desktop writes the local data
folder into model.bim whenever ExportFolder is changed, and a local path can name the computer's user.

It reads every file git would commit: tracked files, and new files that .gitignore does not exclude (Desktop's .pbi
cache and local settings are excluded there). A file fails when it contains:
- a path into a drive's Users folder (drive letter, colon, slash or backslash, Users; any letter case);
- the owner's Windows account name (the public GitHub name crlittle20 is allowed);
- the name of the folder where CareerOS keeps real data;
- an ExportFolder value other than the placeholder C:\\careeros-powerbi-showcase\\data (in a model.bim, or in a .tmdl
  file if Desktop upgraded the project to TMDL).
--fix changes only the ExportFolder value in report/**/model.bim. Anything else it reports must be removed by hand.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PLACEHOLDER = r"C:\careeros-powerbi-showcase\data"
# Spelled in pieces, so that this file does not flag itself.
PATTERNS = {
    "a path into a Users folder": re.compile(r"\b[a-z]:[\\/]+" + "us" + r"ers\b", re.IGNORECASE),
    "the owner's Windows account name": re.compile("cr" + r"lit(?!tle20)", re.IGNORECASE),
    "the name of CareerOS's real-data folder": re.compile("va" + "ult", re.IGNORECASE),
}
PARAMETER = re.compile(r'\s*"((?:[^"]|"")*)"\s*meta\s*\[', re.DOTALL)        # an M text parameter: "value" meta [...]
TMDL_PARAMETER = re.compile(r"^\s*expression\s+'?ExportFolder'?\s*=\s*\"((?:[^\"]|\"\")*)\"", re.MULTILINE)
JSON_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[{}\[\]]', re.DOTALL)              # strings and brackets; nothing else matters here


def relative(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def files_to_check() -> list[Path]:
    try:
        listed = subprocess.run(["git", "-C", str(REPO), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                                capture_output=True, check=True).stdout.decode("utf-8")
        return sorted({REPO / name for name in listed.split("\0") if name and (REPO / name).is_file()})
    except (OSError, subprocess.CalledProcessError):
        print("check_public: git is not available, so every file outside .git is read, ignored ones included.")
        return sorted(p for p in REPO.rglob("*") if p.is_file() and relative(p).split("/")[0] != ".git")


def decode(data: bytes) -> list[str]:
    texts = [data.decode("utf-8", errors="replace")]
    if b"\0" in data:            # UTF-16 text, which some Windows tools write
        texts.append(data.decode("utf-16-le", errors="replace"))
    return texts


def read_json(path: Path) -> tuple[bool, str, object]:
    """(has a byte-order mark, text, parsed JSON); raises ValueError if it does not parse."""
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw[3:].decode("utf-8") if bom else raw.decode("utf-8")
    return bom, text, json.loads(text)


def bim_export_folders(parsed: object) -> list[str | None]:
    """The ExportFolder values of a model.bim (None for one that is not a plain text parameter)."""
    expressions = parsed.get("model", {}).get("expressions", []) if isinstance(parsed, dict) else []
    values = []
    for e in expressions:
        if isinstance(e, dict) and e.get("name") == "ExportFolder":
            m_code = e.get("expression")
            m_code = "\n".join(m_code) if isinstance(m_code, list) else str(m_code)
            found = PARAMETER.match(m_code)
            values.append(found.group(1).replace('""', '"') if found else None)
    return values


def problems_in(path: Path) -> list[str]:
    data = path.read_bytes()
    found = []
    for label, pattern in PATTERNS.items():
        lines = sorted({text.count("\n", 0, m.start()) + 1 for text in decode(data) for m in pattern.finditer(text)})
        if lines:
            shown = ", ".join(map(str, lines[:5])) + (" ..." if len(lines) > 5 else "")
            found.append(f"{label} (line {shown})")
    if path.name == "model.bim":
        try:
            values = bim_export_folders(read_json(path)[2])
        except ValueError:
            return found + ["does not parse as JSON, so its ExportFolder cannot be checked"]
        found += [f"ExportFolder is {'not a plain text value' if v is None else 'not the placeholder'}" for v in values if v != PLACEHOLDER]
    elif path.suffix == ".tmdl":
        text = data.decode("utf-8", errors="replace")
        found += ["ExportFolder is not the placeholder (TMDL: fix by hand)" for m in TMDL_PARAMETER.finditer(text)
                  if m.group(1).replace('""', '"') != PLACEHOLDER]
    return found


def fix_bim(path: Path) -> str:
    """Set ExportFolder back to the placeholder in one model.bim, changing only that one JSON string."""
    try:
        bom, text, parsed = read_json(path)
    except ValueError:
        return "not changed: does not parse as JSON"
    values = bim_export_folders(parsed)
    if values == [PLACEHOLDER]:
        return "ExportFolder is already the placeholder"
    if len(values) != 1 or values[0] is None:
        return f"not changed: expected one plain text ExportFolder parameter, found {len(values)}; fix it by hand"
    tokens = list(JSON_TOKEN.finditer(text))
    stack, close_of, owners = [], {}, []
    for i, token in enumerate(tokens):
        s = token.group()
        if s in ("{", "["):
            stack.append(i)
        elif s in ("}", "]"):
            close_of[stack.pop()] = i
        elif (s == '"ExportFolder"' and i > 0 and tokens[i - 1].group() == '"name"'
              and re.fullmatch(r"\s*:\s*", text[tokens[i - 1].end():token.start()]) and stack and tokens[stack[-1]].group() == "{"):
            owners.append(stack[-1])
    if len(owners) != 1:
        return f"not changed: found {len(owners)} objects named ExportFolder; fix it by hand"
    inside = [t for t in tokens[owners[0] + 1:close_of[owners[0]]] if t.group().startswith('"')
              and PARAMETER.match(json.loads(t.group()))]
    if len(inside) != 1:
        return "not changed: the ExportFolder value was not found; fix it by hand"
    old = json.loads(inside[0].group())
    value = PARAMETER.match(old)
    new = old[:value.start(1)] + PLACEHOLDER + old[value.end(1):]
    fixed = text[:inside[0].start()] + json.dumps(new, ensure_ascii=False) + text[inside[0].end():]
    if bim_export_folders(json.loads(fixed)) != [PLACEHOLDER]:
        return "not changed: the fix did not produce the placeholder; fix it by hand"
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + fixed.encode("utf-8"))
    return "ExportFolder set back to the placeholder"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fix", action="store_true", help="first set ExportFolder back to the placeholder in report/**/model.bim")
    args = parser.parse_args()
    if args.fix:
        for bim in sorted((REPO / "report").rglob("model.bim")):
            print(f"{relative(bim)}: {fix_bim(bim)}")
    files = files_to_check()
    failed = {relative(p): found for p in files if (found := problems_in(p))}
    if not failed:
        print(f"check_public: OK. {len(files)} files checked: nothing private found, and ExportFolder is the placeholder.")
        return 0
    print(f"check_public: FAILED. {len(failed)} of {len(files)} files need attention before a commit:")
    for name, found in failed.items():
        print(f"  {name}: " + "; ".join(found))
    if not args.fix and any("ExportFolder" in f for found in failed.values() for f in found):
        print("Run  python _setup/check_public.py --fix  to set ExportFolder back to the placeholder.")
    print("Anything else listed must be removed by hand.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
