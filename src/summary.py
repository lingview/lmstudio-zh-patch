"""生成 GitHub Actions Job Summary 的 Markdown 表格。

用法：python summary.py <metas_dir> [zip_path]
"""
import json
import os
import sys

VERSION_NOTE = ''


def main():
    metas_dir = sys.argv[1] if len(sys.argv) > 1 else 'dist/metas'
    zip_path = sys.argv[2] if len(sys.argv) > 2 else ''
    lines = ['| 平台 | 原版 sha256 | 补丁后 sha256 | 语言包补键 | 界面替换 | i18n 缺失 | 残余英文 |',
             '| --- | --- | --- | --- | --- | --- | --- |']
    for name in sorted(os.listdir(metas_dir)):
        if not name.endswith('.json'):
            continue
        d = json.load(open(os.path.join(metas_dir, name), encoding='utf-8'))
        p = d.get('patch') or {}
        v = d.get('verify') or {}
        s = d.get('scan') or {}
        lines.append('| %s | `%s` | `%s` | %s | %s | %s | %s |' % (
            d.get('platform', name[:-5]),
            (p.get('bundle_sha256_before') or '')[:12],
            (p.get('bundle_sha256_after') or '')[:12],
            p.get('i18n_keys_added', '?'),
            p.get('display_replaced_total', '?'),
            v.get('total_missing', '?'),
            s.get('untranslated_unique', '?'),
        ))
    print('\n'.join(lines))
    if zip_path:
        print()
        print('汉化包：`%s`' % os.path.basename(zip_path))


if __name__ == '__main__':
    main()