"""Read back exact committed workbook bytes and independent human-input cells."""
from pathlib import Path
import datetime
import hashlib
import json
import re
import xml.etree.ElementTree as ET
import zipfile

QUEUE = Path(__file__).resolve().parent
ROOT = QUEUE.parents[1]
NS = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
RID = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    receipt = json.loads((QUEUE / 'workbook-update-receipt.json').read_text())
    before = Path(receipt['backup'])
    final = ROOT / 'reports/workbook-2026-09-22/outputs/export-04/实验记录与译文评价.xlsx'
    checks = {
        'committed_receipt': receipt['status'] == 'COMMITTED',
        'current_equals_checked_stage': sha(final) == receipt['staged_sha256'] == receipt['current_sha256'],
        'backup_equals_checked_original': sha(before) == receipt['prior_sha256'],
    }
    with zipfile.ZipFile(final) as z:
        checks['zip_crc_ok'] = z.testzip() is None
        sheets = ET.fromstring(z.read('xl/workbook.xml')).findall('s:sheets/s:sheet', NS)
        rels = {e.attrib['Id']: e.attrib['Target'] for e in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
        charts = [n for n in z.namelist() if re.fullmatch(r'xl/(?:drawings/)?charts/chart\d+\.xml', n)]
        checks['sheets_99'] = len(sheets) == 99
        checks['charts_178'] = len(charts) == 178
        counts = {}
        for name, columns, limit in [('有效批次开发逐条', ('L', 'M'), 204), ('有效批次回归逐条', ('L', 'M'), 304), ('有效批次数据', ('J', 'K'), 48)]:
            sheet = next(e for e in sheets if e.attrib['name'] == name)
            target = rels[sheet.attrib[RID]]
            part = target.lstrip('/') if target.startswith('/') else 'xl/' + target
            cells = {e.attrib['r']: e for e in ET.fromstring(z.read(part)).findall('s:sheetData/s:row/s:c', NS)}
            blank = True
            for row in range(5, limit + 1):
                for column in columns:
                    cell = cells.get(column + str(row))
                    if cell is not None and (cell.find('s:f', NS) is not None or ''.join(cell.itertext()).strip()):
                        blank = False
            counts[name] = (limit - 4) * len(columns)
            checks['blank_manual_inputs_' + name] = blank
        checks['new_manual_cells_1088'] = sum(counts.values()) == 1088
    preserved = json.loads((QUEUE / 'workbook-preservation-check.json').read_text())
    checks['preservation_applies_to_exact_saved_bytes'] = preserved['status'] == 'PASS' and preserved['staged_sha256'] == sha(final) and preserved['source_sha256'] == sha(before)
    result = {'status': 'PASS' if all(checks.values()) else 'FAIL', 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'path': str(final), 'sha256': sha(final), 'backup': str(before), 'backup_sha256': sha(before), 'sheets': len(sheets), 'charts': len(charts), 'manual_blank_cells': counts, 'old_cells_and_styles_preserved': preserved['old_cells_and_styles_preserved'], 'old_charts_preserved': preserved['old_charts_preserved'], 'checks': checks}
    (QUEUE / 'workbook-postcommit-check.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
