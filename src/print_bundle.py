"""打印 bundle 路径，供 CI 的 node --check 使用。

用法：python print_bundle.py <install_root>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lsmod

print(lsmod.bundle_path(sys.argv[1] if len(sys.argv) > 1 else lsmod.find_install_dir()))