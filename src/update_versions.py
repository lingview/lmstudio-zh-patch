"""把一次构建的结果合并进 versions.json（支持矩阵），并生成 docs/versions.md。

用法：python update_versions.py --entry dist/pack-0.4.29+2.json [--versions versions.json]
"""
import argparse
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def vkey(v):
    base = v.split('+')[0]
    parts = re.split(r'[.\-]', base)
    nums = []
    for p in parts:
        m = re.match(r'^(\d+)', p)
        nums.append(int(m.group(1)) if m else 0)
    return tuple(nums)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--entry', required=True)
    ap.add_argument('--versions', default=os.path.join(ROOT, 'versions.json'))
    args = ap.parse_args()

    entry = json.load(io.open(args.entry, encoding='utf-8'))
    data = {'schema': 1, 'latest': None, 'versions': []}
    if os.path.exists(args.versions):
        data = json.load(io.open(args.versions, encoding='utf-8'))

    versions = [v for v in data.get('versions', []) if v.get('version') != entry['version']]
    versions.append(entry)
    versions.sort(key=lambda v: vkey(v['version']), reverse=True)
    data['versions'] = versions
    data['latest'] = versions[0]['version'] if versions else None

    io.open(args.versions, 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

    docs = os.path.join(ROOT, 'docs')
    os.makedirs(docs, exist_ok=True)
    lines = ['# 支持版本', '', '| LM Studio | 验证平台 | i18n 缺失 | 界面替换 | 汉化包 |', '| --- | --- | --- | --- | --- |']
    for v in versions:
        pack = v.get('pack', {})
        lines.append('| %s | %s | %s | %s | `%s` |' % (
            v['version'],
            ', '.join(v.get('verified_on', [])),
            v.get('i18n', {}).get('missing', '?'),
            v.get('ui', {}).get('replaced', '?'),
            pack.get('file', ''),
        ))
    io.open(os.path.join(docs, 'versions.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('versions.json updated, latest =', data['latest'])


if __name__ == '__main__':
    main()