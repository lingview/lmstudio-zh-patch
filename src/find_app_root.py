"""在解包目录中定位 LM Studio 根目录（包含 resources/app 或 Contents/Resources/app）。

用法：python find_app_root.py <search_dir>   -> 打印绝对路径
"""
import os
import sys


def _has_bundle(root):
    for name in ('resources', 'Resources'):
        app = os.path.join(root, name, 'app')
        if os.path.isfile(os.path.join(app, 'package.json')) and \
                os.path.isfile(os.path.join(app, '.webpack', 'renderer', 'main_window.js')):
            return True
    return False


def find(search_dir, max_depth=8):
    search_dir = os.path.abspath(search_dir)
    candidates = []
    for base, dirs, files in os.walk(search_dir):
        depth = base[len(search_dir):].count(os.sep)
        if depth > max_depth:
            dirs[:] = []
            continue
        if os.path.basename(base).lower() == 'app' and 'package.json' in files:
            parent = os.path.basename(os.path.dirname(base))
            if parent.lower() == 'resources':
                root = os.path.dirname(os.path.dirname(base))
                if _has_bundle(root):
                    candidates.append(root)
    if not candidates:
        return None
    return min(candidates, key=len)


if __name__ == '__main__':
    root = find(sys.argv[1] if len(sys.argv) > 1 else '.')
    if not root:
        print('NOT_FOUND', file=sys.stderr)
        sys.exit(1)
    print(root)