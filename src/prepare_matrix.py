"""CI 准备阶段：解析版本/平台，生成构建矩阵。

读取环境变量（由 workflow 传入）：
  TAG_INPUT   workflow_dispatch 的 version；tag push 时为空
  REF_NAME    github.ref_name（tag push 时为 v0.4.29-2）
  PLATFORMS   逗号分隔平台
  FORCE       'true' 时忽略 versions.json 已存在
输出到 $GITHUB_OUTPUT：matrix / app_version / tag / skip
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PLATFORMS = {
    'win': {
        'family': 'win', 'platform': 'win32-x64', 'arch': 'x64', 'runs_on': 'windows-latest',
        'os_path': 'win32/x64', 'ext': 'exe', 'suffix': 'x64',
    },
    'mac': {
        'family': 'mac', 'platform': 'darwin-arm64', 'arch': 'arm64',
        'runs_on': os.environ.get('MAC_RUNNER') or 'macos-latest',
        'os_path': 'darwin/arm64', 'ext': 'dmg', 'suffix': 'arm64',
    },
    'linux': {
        'family': 'linux', 'platform': 'linux-x64', 'arch': 'x64', 'runs_on': 'ubuntu-latest',
        'os_path': 'linux/x64', 'ext': 'AppImage', 'suffix': 'x64',
    },
}


def main():
    tag = (os.environ.get('TAG_INPUT') or '').strip()
    if not tag:
        tag = (os.environ.get('REF_NAME') or '').strip()
        if tag.startswith('v'):
            tag = tag[1:]
    m = re.match(r'^(\d+)\.(\d+)\.(\d+)-(\d+)$', tag)
    if not m:
        raise SystemExit('版本 tag 格式应为 X.Y.Z-N，例如 0.4.29-2，收到 %r' % tag)
    app_version = '%s.%s.%s+%s' % m.groups()

    names = [p.strip() for p in (os.environ.get('PLATFORMS') or 'win,mac,linux').split(',') if p.strip()]
    unknown = [n for n in names if n not in PLATFORMS]
    if unknown:
        raise SystemExit('未知平台: %s（可选 win,mac,linux）' % unknown)

    matrix = []
    for n in names:
        p = dict(PLATFORMS[n])
        p['tag'] = tag
        p['app_version'] = app_version
        p['file'] = 'LM-Studio-%s-%s.%s' % (tag, p['suffix'], p['ext'])
        p['url'] = 'https://installers.lmstudio.ai/%s/%s/LM-Studio-%s-%s.%s' % (
            p['os_path'], tag, tag, p['suffix'], p['ext'])
        matrix.append(p)

    skip = 'false'
    force = (os.environ.get('FORCE') or '').strip().lower() == 'true'
    versions_file = os.path.join(ROOT, 'versions.json')
    if not force and os.path.exists(versions_file):
        data = json.load(open(versions_file, encoding='utf-8'))
        if any(v.get('version') == app_version for v in data.get('versions', [])):
            skip = 'true'
            print('versions.json 已包含 %s，跳过构建（force=true 可强制重跑）' % app_version)

    out = os.environ['GITHUB_OUTPUT']
    with open(out, 'a', encoding='utf-8') as f:
        f.write('matrix=%s\n' % json.dumps({'include': matrix}))
        f.write('app_version=%s\n' % app_version)
        f.write('tag=%s\n' % tag)
        f.write('skip=%s\n' % skip)
    print('tag=%s app_version=%s platforms=%s skip=%s' % (tag, app_version, names, skip))


if __name__ == '__main__':
    main()