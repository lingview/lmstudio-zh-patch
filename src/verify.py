"""断言补丁结果：官方 zh_CN 语言包 0 缺失。

用法：python verify.py --install <dir> [--json-report out.json]
退出码 1 表示仍有缺失键（CI 会失败）。
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsmod


def verify(install):
    install = lsmod.normalize_root(install)
    s = io.open(lsmod.bundle_path(install), encoding='utf-8', errors='replace').read()
    ranges, _ = lsmod.module_ranges(s)
    en_map = lsmod.resolve_lang(s, ranges, 'EnglishStrings')
    zh_map = lsmod.resolve_lang(s, ranges, 'ChineseCNStrings')
    if not en_map or not zh_map:
        return {'ok': False, 'error': 'language modules not found'}

    per_ns = {}
    total_missing = 0
    for ns, mid in en_map.items():
        fe = lsmod.flatten(lsmod.read_json_module(s, ranges, mid))
        fz = lsmod.flatten(lsmod.read_json_module(s, ranges, zh_map[ns]))
        missing = [k for k in fe if k not in fz]
        total_missing += len(missing)
        per_ns[ns] = {'en': len(fe), 'zh': len(fz), 'missing': len(missing)}
        if missing:
            print('%-11s en=%-5d zh=%-5d missing=%d  e.g. %s' % (ns, len(fe), len(fz), len(missing), missing[:3]))
        else:
            print('%-11s en=%-5d zh=%-5d ok' % (ns, len(fe), len(fz)))
    print('TOTAL missing', total_missing)
    return {'ok': total_missing == 0, 'total_missing': total_missing, 'namespaces': per_ns}


def main():
    args = sys.argv[1:]
    install = args[args.index('--install') + 1] if '--install' in args else lsmod.find_install_dir()
    report = args[args.index('--json-report') + 1] if '--json-report' in args else None
    result = verify(install)
    if report:
        io.open(report, 'w', encoding='utf-8').write(json.dumps(result, ensure_ascii=False, indent=2))
    if not result['ok']:
        print('FAILED:', result.get('error') or 'missing translation keys')
        sys.exit(1)


if __name__ == '__main__':
    main()