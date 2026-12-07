"""在解包目录中定位 LM Studio 根目录（包含 resources/app/package.json）。

用法：python find_app_root.py <search_dir>   -> 打印绝对路径
"""
import os
import sys


def find(search_dir, max_depth=7):
    search_dir = os.path.abspath(search_dir)
    best = None
    for base, dirs, files in os.walk(search_dir):
        depth = base[len(search_dir):].count(os.sep)
        if depth > max_depth:
            dirs[:] = []
            continue
        if 'package.json' in files and os.path.basename(base) == 'app' \
                and os.path.basename(os.path.dirname(base)) == 'resources':
            root = os.path.dirname(os.path.dirname(base))
            if os.path.exists(os.path.join(root, 'resources', 'app', '.webpack', 'renderer', 'main_window.js')):
                if best is None or len(root) < len(best):
                    best = root
    return best


if __name__ == '__main__':
    root = find(sys.argv[1] if len(sys.argv) > 1 else '.')
    if not root:
        print('NOT_FOUND', file=sys.stderr)
        sys.exit(1)
    print(root)