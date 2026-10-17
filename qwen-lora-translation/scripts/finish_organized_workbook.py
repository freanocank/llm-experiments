"""Add internal navigation and tab order absent from the spreadsheet authoring API.

The existing worksheet cells, drawings, charts and tables remain byte-identical.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from openpyxl import load_workbook

MAIN = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKGREL = 'http://schemas.openxmlformats.org/package/2006/relationships'
N = {'m': MAIN}
ET.register_namespace('x', MAIN)
ET.register_namespace('r', REL)

ORDER = [
    '实验总览', '实验与图表目录', '译文索引',
    '逐条对照', '评测明细', '实验矩阵', '记录与来源',
    '评测汇总', '训练曲线', '训练明细',
    '纯SFT轮数矩阵', '多轮SFT训练明细',
    'SFT参数矩阵', 'SFT参数训练明细',
    'GRPO检查点', 'GRPO训练明细', 'GRPO D矩阵', 'GRPO D训练明细',
    'GRPO F矩阵', 'GRPO F训练明细',
    '扩大SFT矩阵', '扩大SFT训练明细', '扩大SFT续训矩阵', '扩大SFT低学习率',
    '扩大SFT rank16', '扩大SFT rank16明细', '扩大SFT高学习率', '扩大SFT高学习率明细',
    '扩大SFT全32层', '扩大SFT全32层明细', '扩大SFT全32层rank16',
    '扩大SFT全32层rank16明细', '扩大SFT语料v2', '扩大SFT语料v2明细',
]


def quoted(name: str, cell: str) -> str:
    return "'" + name.replace("'", "''") + "'!" + cell


def serialized(root: ET.Element) -> bytes:
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def add_links(xml: bytes, links: list[tuple[str, str]], selected: bool = False) -> bytes:
    root = ET.fromstring(xml)
    views = root.find('m:sheetViews/m:sheetView', N)
    if selected and views is not None:
        views.set('tabSelected', '1')
    if root.find('m:hyperlinks', N) is not None:
        raise ValueError('Unexpected existing hyperlinks')
    element = ET.Element(f'{{{MAIN}}}hyperlinks')
    for ref, location in links:
        ET.SubElement(element, f'{{{MAIN}}}hyperlink', {'ref': ref, 'location': location})
    before = next((i for i, child in enumerate(root)
                   if child.tag.rsplit('}', 1)[-1] in {'pageMargins', 'pageSetup',
                                                        'headerFooter', 'drawing', 'tableParts', 'extLst'}),
                  len(root))
    root.insert(before, element)
    return serialized(root)


def main(target: Path) -> None:
    reader = load_workbook(target, read_only=True, data_only=False)
    if set(reader.sheetnames) != set(ORDER) or len(reader.sheetnames) != 34:
        raise ValueError('Unexpected worksheet set')
    overview = reader['实验总览']
    catalog = reader['实验与图表目录']
    translations = reader['译文索引']
    links = {
        '实验总览': [
            ('H1', quoted('实验总览', 'A1')),
            ('I1', quoted('实验与图表目录', 'A1')),
            ('J1', quoted('译文索引', 'A1')),
        ],
        '实验与图表目录': [],
        '译文索引': [],
    }
    for start, stop in [(7, 15), (21, 26), (32, 41)]:
        for row in range(start, stop + 1):
            sheet = overview[f'I{row}'].value
            if sheet not in reader.sheetnames or overview[f'J{row}'].value != '打开':
                raise ValueError(f'Invalid overview link at row {row}')
            links['实验总览'].append((f'J{row}', quoted(sheet, 'A1')))
    for row in range(6, 37):
        sheet = catalog[f'B{row}'].value
        if sheet not in reader.sheetnames or catalog[f'F{row}'].value != '打开':
            raise ValueError(f'Invalid sheet catalog link at row {row}')
        links['实验与图表目录'].append((f'F{row}', quoted(sheet, 'A1')))
    for row in range(41, 121):
        sheet, anchor = catalog[f'B{row}'].value, catalog[f'E{row}'].value
        if sheet not in reader.sheetnames or not anchor or catalog[f'F{row}'].value != '打开':
            raise ValueError(f'Invalid chart catalog link at row {row}')
        links['实验与图表目录'].append((f'F{row}', quoted(sheet, anchor)))
    for row in range(5, 34):
        column = translations[f'C{row}'].value
        if not column or translations[f'F{row}'].value != '打开':
            raise ValueError(f'Invalid translation link at row {row}')
        links['译文索引'].append((f'F{row}', quoted('逐条对照', f'{column}4')))
    reader.close()

    with zipfile.ZipFile(target, 'r') as original:
        parts = set(original.namelist())
        wb = ET.fromstring(original.read('xl/workbook.xml'))
        sheets = wb.find('m:sheets', N)
        if sheets is None or len(sheets) != 34:
            raise ValueError('Workbook sheet list differs')
        by_name = {sheet.attrib['name']: sheet for sheet in sheets}
        if set(by_name) != set(ORDER):
            raise ValueError('Workbook order set differs')
        if wb.find('m:definedNames', N) is not None:
            raise ValueError('Scoped defined names need rebasing before reorder')
        sheets[:] = [by_name[name] for name in ORDER]
        book_views = wb.find('m:bookViews', N)
        if book_views is None:
            book_views = ET.Element(f'{{{MAIN}}}bookViews')
            wb.insert(list(wb).index(sheets), book_views)
        view = book_views.find('m:workbookView', N)
        if view is None:
            view = ET.SubElement(book_views, f'{{{MAIN}}}workbookView')
        view.set('activeTab', '0')
        view.set('firstSheet', '0')
        rels = ET.fromstring(original.read('xl/_rels/workbook.xml.rels'))
        relationships = {x.attrib['Id']: x.attrib['Target'] for x in rels}
        targets = {}
        for name in links:
            rid = by_name[name].attrib[f'{{{REL}}}id']
            target_part = relationships[rid]
            part = target_part.lstrip('/') if target_part.startswith('/') else (
                target_part if target_part.startswith('xl/') else f'xl/{target_part}')
            if part not in parts:
                raise ValueError(f'Missing sheet part {part}')
            targets[part] = (name, links[name])
        replacement = {'xl/workbook.xml': serialized(wb)}
        for part, (name, destinations) in targets.items():
            replacement[part] = add_links(original.read(part), destinations,
                                          selected=(name == '实验总览'))
        with tempfile.NamedTemporaryFile(prefix='.organized-', suffix='.xlsx',
                                         dir=target.parent, delete=False) as handle:
            temp_path = Path(handle.name)
        try:
            with zipfile.ZipFile(temp_path, 'w') as output:
                for member in original.infolist():
                    output.writestr(member, replacement.get(member.filename,
                                                            original.read(member.filename)))
            with zipfile.ZipFile(temp_path) as check:
                if check.testzip() is not None:
                    raise ValueError('ZIP verification failed')
            os.replace(temp_path, target)
        finally:
            if temp_path.exists():
                temp_path.unlink()
    print({'file': str(target), 'tabs': len(ORDER),
           'internal_links': sum(map(len, links.values()))})


if __name__ == '__main__':
    main(Path(sys.argv[1]))
