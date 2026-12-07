"""定位 LM Studio 安装目录与 main_window.js 中的语言包模块。

不依赖固定 webpack module id —— LM Studio 每次发版 id 都会变。
"""
import io
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))

MOD_RE = re.compile(r'(?<![\w$.])(\d{2,7}):(?:function\((\w+),(\w+),(\w+)\)|\((\w+)\)=>|(\w+)=>)\{')


def app_dir(root):
    """返回 <root>/resources/app；macOS 为 <App>.app/Contents/Resources/app。"""
    for name in ('resources', 'Resources'):
        p = os.path.join(root, name, 'app')
        if os.path.isdir(p):
            return p
    return None


def normalize_root(path):
    """把 .app 或任意上层目录归一化成包含 resources/app 的根目录。"""
    if not path:
        return path
    path = os.path.abspath(path)
    if path.lower().endswith('.app'):
        cand = os.path.join(path, 'Contents')
        if app_dir(cand):
            return cand
    if app_dir(path):
        return path
    # 向下找一层（例如解包目录对了一层）
    for name in sorted(os.listdir(path) if os.path.isdir(path) else []):
        sub = os.path.join(path, name)
        if os.path.isdir(sub) and app_dir(sub):
            return sub
    return path


def find_install_dir():
    """优先读取 LM Studio 自己记录的安装路径，其次尝试常见位置。"""
    candidates = []
    loc = os.path.join(os.path.expanduser('~'), '.lmstudio', '.internal', 'app-install-location.json')
    if os.path.exists(loc):
        try:
            p = json.load(io.open(loc, encoding='utf-8')).get('path')
            if p:
                candidates.append(os.path.dirname(p))
        except Exception:
            pass
    candidates += [
        r'D:\software\lmstudio\LM Studio',
        '/Applications/LM Studio.app',
        os.path.join(os.environ.get('LOCALAPPDATA', ''), 'LM Studio'),
        os.path.join(os.environ.get('PROGRAMFILES', ''), 'LM Studio'),
    ]
    for c in candidates:
        if not c:
            continue
        c = normalize_root(c)
        if app_dir(c) and os.path.exists(os.path.join(app_dir(c), 'package.json')):
            return c
    raise SystemExit('未找到 LM Studio 安装目录，请用 --install 指定')


def bundle_path(install):
    return os.path.join(app_dir(normalize_root(install)), '.webpack', 'renderer', 'main_window.js')


def version(install):
    try:
        pkg = json.load(io.open(os.path.join(app_dir(normalize_root(install)), 'package.json'),
                                encoding='utf-8'))
        return pkg.get('version', '?')
    except Exception:
        return '?'


def module_ranges(s):
    out = {}
    ms = list(MOD_RE.finditer(s))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(s)
        out[m.group(1)] = (m.start(), end)
    return out, (ms[0].start() if ms else 0)


def _alias_map(seg):
    return dict(re.findall(r'([A-Za-z_$][\w$]*)=r\(a\((\d+)\)\)', seg))


def _parse_module(seg, name):
    """在单个模块文本里解析 e.<name> 的 {ns: moduleId} 映射；失败返回 None。"""
    m = re.search(r'e\.%s=(\w+);' % name, seg)
    if m:
        var = m.group(1)
        j = seg.rfind(var + '={')
        if j >= 0:
            end = seg.find('}', j)
            pairs = re.findall(r'(\w+):(\w+)\.default', seg[j:end + 1])
            if pairs:
                alias = _alias_map(seg)
                got = {ns: alias[v] for ns, v in pairs if v in alias}
                if got:
                    return got
    j = seg.find('e.%s={' % name)
    if j >= 0:
        end = seg.find('}', j)
        pairs = re.findall(r'(\w+):(\w+)\.default', seg[j:end + 1])
        if pairs:
            alias = _alias_map(seg)
            got = {ns: alias[v] for ns, v in pairs if v in alias}
            if got:
                return got
    return None


def resolve_lang(s, ranges, name, _depth=0):
    """返回 {namespace: module_id}。支持对象字面量、变量、defineProperty 代理三种写法。"""
    if _depth > 3:
        return {}
    for mid, (a, b) in ranges.items():
        seg = s[a:b]
        if ('e.%s' % name) not in seg:
            continue
        got = _parse_module(seg, name)
        if got:
            return got
        m = re.search(r'Object\.defineProperty\(e,"%s",\{[^}]*return (\w+)\.%s' % (name, name), seg)
        if m:
            ref = m.group(1)
            m2 = re.search(r'\b%s=a\((\d+)\)' % re.escape(ref), seg)
            if m2 and m2.group(1) in ranges:
                sub = s[ranges[m2.group(1)][0]:ranges[m2.group(1)][1]]
                got = _parse_module(sub, name)
                if got:
                    return got
    return {}


def json_literal(seg):
    k = seg.find('JSON.parse(')
    start = k + len('JSON.parse(')
    q = seg[start]
    i = start + 1
    while True:
        ch = seg[i]
        if ch == '\\':
            i += 2
            continue
        if ch == q:
            break
        i += 1
    return start, i + 1


def read_json_module(s, ranges, mid, workdir=None):
    a, b = ranges[mid]
    seg = s[a:b]
    start, end = json_literal(seg)
    literal = seg[start:end]
    d = workdir or os.path.join(HERE, '..', '_tmp')
    os.makedirs(d, exist_ok=True)
    js = os.path.join(d, 'x.js')
    out = os.path.join(d, 'x.json')
    io.open(js, 'w', encoding='utf-8').write(
        "require('fs').writeFileSync(%r, JSON.stringify(JSON.parse(%s)))" % (out, literal))
    subprocess.run(['node', js], check=True)
    return json.loads(io.open(out, encoding='utf-8').read())


def flatten(d, prefix=''):
    out = {}
    for k, v in d.items():
        key = prefix + '.' + k if prefix else k
        if isinstance(v, dict):
            out.update(flatten(v, key))
        else:
            out[key] = v
    return out