"""合并单平台的补丁/校验/扫描结果，供 make_pack.py 汇总。

用法：
  python collect_meta.py --platform win32-x64 --patch p.json --verify v.json --scan s.json -o out.json
"""
import argparse
import io
import json
import os


def load(p):
    if p and os.path.exists(p):
        return json.load(io.open(p, encoding='utf-8'))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--platform', required=True)
    ap.add_argument('--patch', required=True)
    ap.add_argument('--verify', required=True)
    ap.add_argument('--scan', required=True)
    ap.add_argument('-o', '--out', required=True)
    args = ap.parse_args()

    data = {
        'platform': args.platform,
        'patch': load(args.patch),
        'verify': load(args.verify),
        'scan': load(args.scan),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    io.open(args.out, 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=2))
    print('meta ->', args.out)


if __name__ == '__main__':
    main()