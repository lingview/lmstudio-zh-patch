"""把 src + translations 打包成用户可下载的汉化包（不含 LM Studio 代码）。

用法：
    python make_pack.py --version 0.4.29+2 --tag 0.4.29-2 --metas dist/metas --out dist
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

CMD_APPLY = """@echo off
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0patch_zh.py"
echo.
pause
"""
CMD_RESTORE = """@echo off
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0patch_zh.py" --restore
echo.
pause
"""
CMD_UNIX = """#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python3 patch_zh.py "$@"
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load_metas(metas_dir):
    metas = {}
    for name in sorted(os.listdir(metas_dir)):
        if not name.endswith('.json'):
            continue
        data = json.load(io.open(os.path.join(metas_dir, name), encoding='utf-8'))
        platform = data.get('platform') or name[:-5]
        metas[platform] = data
    return metas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', required=True, help='app version, e.g. 0.4.29+2')
    ap.add_argument('--tag', required=True, help='installer tag, e.g. 0.4.29-2')
    ap.add_argument('--metas', required=True)
    ap.add_argument('--out', default=os.path.join(ROOT, 'dist'))
    args = ap.parse_args()

    metas = load_metas(args.metas)
    if not metas:
        raise SystemExit('no meta files found in %s' % args.metas)

    first = next(iter(metas.values()))
    if first.get('patch', {}).get('app_version') != args.version:
        raise SystemExit('meta version %r != requested %r' % (first.get('patch', {}).get('app_version'), args.version))

    key = args.version.replace('+', '_')
    os.makedirs(args.out, exist_ok=True)
    staging = os.path.join(args.out, '_stage', 'lmstudio-zh-%s' % key)
    if os.path.isdir(staging):
        shutil.rmtree(staging)
    os.makedirs(staging)

    for name in ('patch_zh.py', 'lsmod.py'):
        shutil.copy2(os.path.join(HERE, name), os.path.join(staging, name))
    shutil.copytree(os.path.join(ROOT, 'translations'), os.path.join(staging, 'translations'))
    shutil.copy2(os.path.join(ROOT, 'PACK_README.md'), os.path.join(staging, 'README.md'))

    io.open(os.path.join(staging, '应用汉化.cmd'), 'w', encoding='utf-8', newline='\r\n').write(CMD_APPLY)
    io.open(os.path.join(staging, '还原原版.cmd'), 'w', encoding='utf-8', newline='\r\n').write(CMD_RESTORE)
    io.open(os.path.join(staging, 'apply.sh'), 'w', encoding='utf-8', newline='\n').write(CMD_UNIX)
    os.chmod(os.path.join(staging, 'apply.sh'), 0o755)

    platforms = {}
    for name, data in metas.items():
        platforms[name] = {
            'bundle_sha256_before': data.get('patch', {}).get('bundle_sha256_before'),
            'bundle_sha256_after': data.get('patch', {}).get('bundle_sha256_after'),
            'i18n_keys_added': data.get('patch', {}).get('i18n_keys_added'),
            'display_replaced_total': data.get('patch', {}).get('display_replaced_total'),
            'i18n_missing_after': data.get('verify', {}).get('total_missing'),
            'untranslated_remaining': data.get('scan', {}).get('untranslated_unique'),
        }

    manifest = {
        'schema': 1,
        'version': args.version,
        'installer_tag': args.tag,
        'platforms': platforms,
        'i18n': first.get('verify', {}).get('namespaces'),
        'dictionary_size': first.get('patch', {}).get('dictionary_size'),
        'built_at': os.environ.get('BUILD_TIME') or None,
    }
    io.open(os.path.join(staging, 'manifest.json'), 'w', encoding='utf-8').write(
        json.dumps(manifest, ensure_ascii=False, indent=2))

    zip_path = os.path.join(args.out, 'lmstudio-zh-%s.zip' % key)
    if os.path.exists(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for base, _, files in os.walk(staging):
            for f in files:
                full = os.path.join(base, f)
                arc = os.path.relpath(full, os.path.dirname(staging))
                zf.write(full, arc)

    entry = {
        'version': args.version,
        'installer_tag': args.tag,
        'verified_on': sorted(platforms.keys()),
        'original_bundle_sha256': {k: v['bundle_sha256_before'] for k, v in platforms.items()},
        'patched_bundle_sha256': {k: v['bundle_sha256_after'] for k, v in platforms.items()},
        'i18n': {
            'en': sum(v['en'] for v in (manifest['i18n'] or {}).values()),
            'zh': sum(v['zh'] for v in (manifest['i18n'] or {}).values()),
            'missing': sum(v.get('missing', 0) for v in (manifest['i18n'] or {}).values()),
        },
        'ui': {
            'replaced': first.get('patch', {}).get('display_replaced_total'),
            'untranslated': sum(v['untranslated_remaining'] or 0 for v in platforms.values()) // max(len(platforms), 1),
        },
        'pack': {
            'file': os.path.basename(zip_path),
            'sha256': sha256(zip_path),
            'size': os.path.getsize(zip_path),
        },
        'checked_at': os.environ.get('BUILD_TIME') or None,
    }
    entry_path = os.path.join(args.out, 'pack-%s.json' % key)
    io.open(entry_path, 'w', encoding='utf-8').write(json.dumps(entry, ensure_ascii=False, indent=2))

    print('pack:', zip_path)
    print('size:', entry['pack']['size'], 'sha256:', entry['pack']['sha256'])
    print('entry:', entry_path)


if __name__ == '__main__':
    main()