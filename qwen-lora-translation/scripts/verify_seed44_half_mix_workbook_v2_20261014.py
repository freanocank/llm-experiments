"""Independent OOXML check of the saved appendix and all pre-existing cells."""
import hashlib
import json
import posixpath
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "reports/seed44-half-mix-queue-20261014"
REPORT = ROOT / "reports/seed44-half-mix-20261014"
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
CHART_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"
DRAW_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"


def read(path):
    return json.loads(path.read_text())


def canonical(element):
    if element is None:
        return None
    return (element.tag, tuple(sorted(element.attrib.items())), element.text or "",
            tuple(canonical(c) for c in element))


class Book:
    def __init__(self, path):
        self.zip = zipfile.ZipFile(path)
        assert self.zip.testzip() is None
        shared = []
        if "xl/sharedStrings.xml" in self.zip.namelist():
            shared = ["".join(e.itertext()) for e in ET.fromstring(self.zip.read("xl/sharedStrings.xml"))]
        self.shared = shared
        book = ET.fromstring(self.zip.read("xl/workbook.xml"))
        targets = {r.attrib["Id"]: r.attrib["Target"] for r in ET.fromstring(self.zip.read("xl/_rels/workbook.xml.rels"))}
        self.tabs = {}
        self.tab_files = {}
        for sheet in book.find("s:sheets", NS):
            target = targets[sheet.attrib["{" + NS["r"] + "}id"]]
            name = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("xl", target))
            self.tabs[sheet.attrib["name"]] = ET.fromstring(self.zip.read(name))
            self.tab_files[sheet.attrib["name"]] = name
        self.styles = ET.fromstring(self.zip.read("xl/styles.xml"))
        self.formats = {e.attrib["numFmtId"]: e.attrib["formatCode"] for e in self.styles.findall("s:numFmts/s:numFmt", NS)}
        self.xfs = self.styles.find("s:cellXfs", NS)
        types = ET.fromstring(self.zip.read("[Content_Types].xml"))
        self.chart_files = [e.attrib["PartName"].lstrip("/") for e in types if e.attrib.get("ContentType") == "application/vnd.openxmlformats-officedocument.drawingml.chart+xml"]

    def table_xml(self, sheet):
        part = self.tabs[sheet].find("s:tableParts", NS)
        if part is None:
            return []
        path = self.tab_files[sheet]
        rel_path = posixpath.join(posixpath.dirname(path), "_rels", posixpath.basename(path) + ".rels")
        rels = {r.attrib["Id"]: r for r in ET.fromstring(self.zip.read(rel_path))}
        result = []
        for node in part:
            rel = rels[node.attrib["{" + NS["r"] + "}id"]]
            assert rel.attrib["Type"].endswith("/table")
            target = rel.attrib["Target"]
            filename = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
            result.append(canonical(ET.fromstring(self.zip.read(filename))))
        return result

    def style(self, cell):
        xf = self.xfs[int(cell.attrib.get("s", 0))]
        attrs = dict(xf.attrib)
        resolved = {}
        for attr, collection in [("fontId", "fonts"), ("fillId", "fills"), ("borderId", "borders")]:
            resolved[attr] = canonical(self.styles.find("s:" + collection, NS)[int(attrs.pop(attr, 0))])
        format_id = attrs.pop("numFmtId", "0")
        resolved["number_format"] = self.formats.get(format_id, format_id)
        resolved["xf_attrs"] = tuple(sorted(attrs.items()))
        resolved["xf_children"] = tuple(canonical(e) for e in xf)
        return resolved

    def cells(self, sheet):
        result = {}
        for c in self.tabs[sheet].findall(".//s:sheetData/s:row/s:c", NS):
            t, v = c.attrib.get("t"), c.find("s:v", NS)
            if t == "s":
                value = self.shared[int(v.text)]
            elif t == "inlineStr":
                value = "".join(c.find("s:is", NS).itertext())
            elif v is None:
                value = ""
            elif t in ("str", "e"):
                value = v.text or ""
            else:
                value = float(v.text)
            formula = c.find("s:f", NS)
            result[c.attrib["r"]] = {"value": value, "formula": formula.text if formula is not None else None,
                                     "style": self.style(c)}
        return result


def equal_value(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-12 * max(1, abs(a))
    return a == b


def main():
    source = read(QUEUE / "workbook-source.json")
    original = Path(source["path"])
    path = original.with_name(original.stem + ".half-stage.xlsx")
    assert hashlib.sha256(original.read_bytes()).hexdigest() == source["sha256"], "Protect changes made by user"
    old = Book(QUEUE / "source-before-half.xlsx")
    new = Book(path)
    names = list(old.tabs) + ["半幅参数平均", "半幅500对照", "半幅训练侧"]
    assert len(old.tabs) == 5 and list(new.tabs) == names
    preserved = 0
    for sheet in old.tabs:
        prior, after = old.cells(sheet), new.cells(sheet)
        assert prior.keys() == after.keys(), (sheet, "old cell set")
        for cell, p in prior.items():
            q = after[cell]
            assert equal_value(p["value"], q["value"]), (sheet, cell, "value")
            assert p["formula"] == q["formula"], (sheet, cell, "formula")
            assert p["style"] == q["style"], (sheet, cell, "style")
            preserved += 1
        for feature in ["sheetViews", "cols", "mergeCells", "conditionalFormatting", "sheetProtection", "autoFilter"]:
            assert [canonical(e) for e in old.tabs[sheet].findall("s:" + feature, NS)] == [canonical(e) for e in new.tabs[sheet].findall("s:" + feature, NS)], (sheet, feature)
        assert old.table_xml(sheet) == new.table_xml(sheet), (sheet, "resolved native table XML")
        assert [r.attrib for r in old.tabs[sheet].findall("s:sheetData/s:row", NS)] == [r.attrib for r in new.tabs[sheet].findall("s:sheetData/s:row", NS)], (sheet, "row dimensions")
    assert len(old.chart_files) == len(new.chart_files) == 4
    for prior, after in zip(old.chart_files, new.chart_files):
        left, right = ET.fromstring(old.zip.read(prior)), ET.fromstring(new.zip.read(after))
        assert canonical(left) == canonical(right), (prior, after, "native chart XML")
        assert right.findall(".//{" + CHART_NS + "}f")
        assert any(c.attrib.get("val") == "2563EB" for c in right.findall(".//{" + DRAW_NS + "}srgbClr"))
    data = read(REPORT / "archive-data.json")
    key = data["key"]
    raw = new.cells("半幅500对照")
    def value(cells, address):
        return cells.get(address, {}).get("value", "")
    for i, row in enumerate(data["rows"], 2):
        expected = {"A": "开发200" if row["split"] == "dev200" else "回归300", "B": row["segment_id"],
                    "C": row["source"], "D": row["reference"], "E": row["translations"]["Seed44_parent"],
                    "F": row["translations"]["seed44_semantic61_dpo"], "G": row["translations"][key],
                    "H": row["translations"]["DS_01"]}
        for col, expected_value in expected.items():
            assert value(raw, col + str(i)) == expected_value, (i, col)
        for col, system in [("I", "Seed44_parent"), ("J", "seed44_semantic61_dpo"), ("K", key)]:
            assert equal_value(value(raw, col + str(i)), row["COMET"][system]), (i, col)
        assert value(raw, "L" + str(i)) == value(raw, "M" + str(i)) == ""
    diag = new.cells("半幅训练侧")
    notes = {r["segment_id"]: r["assessment"] for r in read(REPORT / "semantic-review.json")["training_side"]}
    for i, row in enumerate(data["side"], 2):
        for col, expected_value in [("A", row["segment_id"]), ("B", row["source"]), ("C", row["reference"]),
                                    ("D", row["parent"]), ("E", row["full_DPO"]), ("F", row["half"]), ("G", notes[row["segment_id"]])]:
            assert value(diag, col + str(i)) == expected_value, (i, col)
        assert value(diag, "H" + str(i)) == value(diag, "I" + str(i)) == ""
    summary, row_number = new.cells("半幅参数平均"), 5
    for split in ["dev200", "regression300"]:
        s = data["summaries"][split]
        for system in ["Seed44_parent", "seed44_semantic61_dpo", key, "DeepSeek10"]:
            for col, metric in [("C", "COMET"), ("D", "BLEU"), ("E", "chrF")]:
                expected = s["contrasts"][metric]["DeepSeek10"]["mean"] if system == "DeepSeek10" else s["metrics"][metric][system]
                assert abs(value(summary, col + str(row_number)) - expected) < 1e-10, (row_number, col)
            row_number += 1
    for sheet, cols, end in [("500条对照", ["K", "L"], 502), ("61对偏好", ["F", "G"], 63), ("训练侧对照", ["I", "J"], 14)]:
        a, b = old.cells(sheet), new.cells(sheet)
        for row in range(2, end):
            for col in cols:
                assert value(a, col + str(row)) == value(b, col + str(row)), "Preserve human reviews"
    for sheet in names:
        assert not any(c["value"] in ["#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#NUM!", "#SPILL!", "#CALC!"] for c in new.cells(sheet).values() if isinstance(c["value"], str)), sheet
    result = {"status": "PASS", "utc": datetime.now(timezone.utc).isoformat(), "file": str(path),
              "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "ZIP_CRC": True,
              "sheets": 8, "native_charts": 4, "preserved_cells_values_formulas_resolved_styles": preserved,
              "old_native_chart_XML_exact": True, "old_table_bindings_resolved_and_full_XML_exact": True, "all_old_human_reviews_preserved": True,
              "new_full500_and12_texts_scores_notes_exact": True, "new_human_blank_cells": 1024,
              "original_human_review_slots": 1146, "all_summary_metrics_reconciled": True,
              "visual_review": "SEPARATE_REQUIRED", "original_source_sha256": source["sha256"]}
    out = QUEUE / "workbook-independent-audit.json"
    with out.open("x") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k not in ("file",)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
