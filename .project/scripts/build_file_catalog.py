#!/usr/bin/env python3
"""Regenerate the bilingual file map; read names/docstrings, never run experiment code."""
import ast
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP = {'.git', '.organization', '.venv', 'venv', 'node_modules', '__pycache__', 'models', '.cache',
        '.pytest_cache', '.mypy_cache', 'validation-libs'}
OUTPUT = ROOT / '.project/docs/file-catalog.md'


def inventory():
    rows = []
    for parent, dirs, files in os.walk(ROOT, followlinks=False):
        dirs[:] = sorted(d for d in dirs
                         if (d not in SKIP or (d == 'models' and Path(parent).name == 'frozen'))
                         and not d.startswith('.venv-')
                         and not (Path(parent) / d).is_symlink())
        for name in sorted(files):
            if name == '.DS_Store' or name.startswith('._') or name.startswith('.~'):
                continue
            path = Path(parent) / name
            if not path.is_symlink():
                rows.append(path.relative_to(ROOT).as_posix())
    return sorted(rows)


def describe(path, rules):
    relative = path.relative_to(ROOT).as_posix()
    for rule in rules['files']:
        if path.match(rule['pattern']):
            return rule['zh'], rule['en']
    # A module's own first description is evidence about intended use, not proof of execution.
    if path.suffix == '.py':
        try:
            doc = ast.get_docstring(ast.parse(path.read_text(encoding='utf-8')))
        except (SyntaxError, UnicodeError):
            doc = None
        if doc:
            first = doc.strip().splitlines()[0].replace('`', "'")
            return '脚本；作者说明：' + first, 'Script; purpose quoted from its module description above.'
    return rules['fallbacks'].get(path.suffix, ['辅助文件；具体语义见所属批次说明', 'Supporting file; consult the owning batch for its specific meaning'])


def main():
    rules = json.loads((ROOT / '.project/docs/file-roles.json').read_text(encoding='utf-8'))
    rows = inventory()
    if OUTPUT.relative_to(ROOT).as_posix() not in rows:
        rows.append(OUTPUT.relative_to(ROOT).as_posix())
        rows.sort()
    groups = {}
    for relative in rows:
        groups.setdefault(str(Path(relative).parent), []).append(relative)
    lines = [
        '# File catalog / 全量文件用途清单', '',
        '[English overview](../../README.md) | [中文总说明](../README_ZH.md)', '',
        'This catalog expands project-owned files, including repeated record folders and local-only attachments. Descriptions explain file roles; they do not validate research findings.',
        '本清单逐项展开项目文件，包括重复记录目录与本地附件。用途根据目录分工、文件命名及脚本说明整理；不重新解释实验结果。没有专门说明的文件仅标注存储类型，不猜测结论。', '',
        'Git internals, virtual environments, installed dependencies, caches, model weights and maintenance backups are represented in the README but their contents are not enumerated here.',
        'Git 内部文件、虚拟环境、已安装依赖、缓存、模型权重和维护备份只在 README 解释整类用途，不展开其内部文件。忽略规则中的附件仍可能列于下方，克隆后不一定存在。', '',
        f'Inventory: **{len(rows)} files**, **{len(groups)} directories with files**. / 本次列出 **{len(rows)} 个文件**、**{len(groups)} 个含文件目录**。', '',
        'Regenerate from the repository root / 从仓库根目录更新：', '',
        '```sh', 'python3 .project/scripts/build_file_catalog.py', '```', '',
    ]
    for folder, names in groups.items():
        lines.extend([f'## `{folder}/`', ''])
        context = next((x for x in sorted(rules['directories'], key=lambda x: len(x['path']), reverse=True)
                        if folder == x['path'] or folder.startswith(x['path'] + '/')), None)
        if context:
            lines.extend([context['zh'] + ' / ' + context['en'], ''])
        for name in names:
            zh, en = describe(ROOT / name, rules)
            # Plain paths keep local-only artifacts from becoming broken GitHub hyperlinks.
            lines.append(f'- `{Path(name).name}` — {zh} / {en}')
        lines.append('')
    OUTPUT.write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps({'output': str(OUTPUT), 'files': len(rows), 'directories': len(groups)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
