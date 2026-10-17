"""Independently read the exported XLSX ZIP and compare its 200 review rows."""

from __future__ import annotations

import hashlib
import json
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / "reports/deepseek-repeat-workbook-20260923/outputs/export-04/DeepSeek十轮译文对照.xlsx"
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def value(cell: ET.Element | None, strings: list[str]):
    if cell is None:
        return None
    kind = cell.get("t")
    if kind == "inlineStr":
        return "".join((t.text or "") for t in cell.iter(f"{NS}t"))
    node = cell.find(f"{NS}v")
    if node is None:
        return None
    if kind == "s":
        return strings[int(node.text)]
    if kind in ("str", "e"):
        return node.text
    return float(node.text) if "." in node.text else int(node.text)


def main() -> None:
    errors = []
    local = load(ROOT / "reports/sft-expanded-expanded_depth32-20260923/comparison.local.json")
    scores = ROOT / "reports/deepseek-repeat-scores-20260923"
    rounds = [load(scores / f"round-{i:02d}-scores.local.json") for i in range(1, 11)]
    with zipfile.ZipFile(BOOK) as z:
        names = z.namelist()
        charts = [n for n in names if "/charts/chart" in n and n.endswith(".xml")]
        if len(charts) != 2:
            errors.append(f"chart_count={len(charts)}")
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        sheetnames = [s.get("name") for s in wb.findall(f"{NS}sheets/{NS}sheet")]
        if sheetnames != ["十轮结果", "逐条译文"]:
            errors.append(f"sheetnames={sheetnames}")
        strings = []
        if "xl/sharedStrings.xml" in names:
            ss = ET.fromstring(z.read("xl/sharedStrings.xml"))
            strings = ["".join((t.text or "") for t in si.iter(f"{NS}t")) for si in ss.findall(f"{NS}si")]
        detail = ET.fromstring(z.read("xl/worksheets/sheet2.xml"))
        cells = {c.get("r"): c for c in detail.iter(f"{NS}c")}
        for i in range(200):
            row = i + 6
            expected = {
                "A": local[i]["segment_id"],
                "B": local[i]["key"],
                "C": local[i]["source"],
                "D": local[i]["reference"],
                "G": local[i]["expanded_depth32"],
                "H": local[i]["deepseek"],
            }
            for j, column in enumerate("IJKLMNOPQR"):
                expected[column] = rounds[j][i]["new_deepseek"]
            for column, want in expected.items():
                actual = value(cells.get(f"{column}{row}"), strings)
                if actual != want:
                    errors.append(f"row{row}-{column}")
            for column in ("E", "F"):
                if value(cells.get(f"{column}{row}"), strings) not in (None, ""):
                    errors.append(f"human_note_not_blank_{row}-{column}")
        pane = detail.find(f"{NS}sheetViews/{NS}sheetView/{NS}pane")
        if pane is None or pane.get("ySplit") != "5" or pane.get("xSplit") != "4":
            errors.append("freeze_panes")
        for chart in charts:
            contents = z.read(chart)
            if b"#REF!" in contents:
                errors.append(f"bad_chart_ref_{chart}")
    result = {
        "workbook": str(BOOK.relative_to(ROOT)),
        "sha256": hashlib.sha256(BOOK.read_bytes()).hexdigest(),
        "sheets": sheetnames,
        "chart_count": len(charts),
        "records": 200,
        "translated_system_columns": 12,
        "editable_review_columns": ["E", "F"],
        "errors": errors,
    }
    dest = BOOK.with_name("independent-verification.json")
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
