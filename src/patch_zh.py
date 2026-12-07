"""LM Studio 简体中文汉化补丁

用法：
    python patch_zh.py                       自动查找安装目录并打补丁
    python patch_zh.py --install "D:\\path"   指定安装目录（或用 .app / Contents）
    python patch_zh.py --expect-version 0.4.29+2   校验目标版本，不符则失败
    python patch_zh.py --no-backup           不写备份（CI 用）
    python patch_zh.py --json-report out.json      输出机器可读统计
    python patch_zh.py --restore             从备份还原

设计要点：
- 工具与译文放在应用目录之外，LM Studio 升级不会删除。
- 不依赖固定 webpack module id（每次发版都会变），运行时动态定位语言包模块。
- 译文按「通用 + 版本覆盖」组织：translations/common + translations/<版本>。
"""
import hashlib
import io
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsmod

DISPLAY_ATTRS = (
    'children', 'placeholder', 'title', 'label', 'description', 'tooltip',
    'text', 'message', 'hint', 'header', 'subtitle', 'displayName',
)
NAV_LABELS = [
    ('Chat', '对话'), ('Library', '模型库'), ('Discover', '发现'),
    ('Developer', '开发者'), ('Settings', '设置'), ('LLMs', 'LLM'),
    ('Text Embedding', '文本嵌入'), ('Decision Models', '决策模型'),
    ('Drafters', '草稿模型'), ('View All', '查看全部'),
]
TEMPLATES = [
    ('`${t} mins ago`', '`${t} 分钟前`'),
    ('`${t} hours ago`', '`${t} 小时前`'),
    ('`${t} days ago`', '`${t} 天前`'),
    ('`Fits on ${i}`', '`适配 ${i}`'),
    ('Staff picks up to ', '编辑推荐最多 '),
    ('o??"Copy"', 'o??"复制"'),
    ('s="Copy"', 's="复制"'),
]


def repo_root():
    if os.path.isdir(os.path.join(HERE, 'translations')):
        return HERE          # 发布包形态：patch_zh.py 与 translations 同级
    parent = os.path.dirname(HERE)
    return parent            # 仓库形态：src/patch_zh.py


ROOT = repo_root()
TRANS = os.path.join(ROOT, 'translations')


def js_unescape(v):
    return v.replace('\\"', '"').replace('\\\\', '\\')


def js_escape(v):
    return v.replace('\\', '\\\\').replace('"', '\\"')


def sha256_file(path):
    h = hashlib.sha256()
    with io.open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def version_dir_name(app_version):
    """0.4.29+2 -> 0.4.29；0.4.29-beta.1+2 -> 0.4.29-beta.1"""
    return app_version.split('+')[0]


def _load_json_dir(path, zh, i18n):
    if not os.path.isdir(path):
        return
    for name in sorted(os.listdir(path)):
        if not name.endswith('.json'):
            continue
        full = os.path.join(path, name)
        data = json.load(io.open(full, encoding='utf-8'))
        if name == 'zh_i18n.json':
            for ns, payload in data.items():
                i18n.setdefault(ns, {}).update(payload)
        else:
            zh.update(data)


def load_dict(app_version):
    zh, i18n = {}, {}
    _load_json_dir(os.path.join(TRANS, 'common'), zh, i18n)
    _load_json_dir(os.path.join(TRANS, version_dir_name(app_version)), zh, i18n)
    return zh, i18n


def patch_i18n(s, ranges, zh_map, translations):
    added = {}
    for ns, payload in translations.items():
        mid = zh_map.get(ns)
        if not mid or not payload:
            continue
        a, b = ranges[mid]
        seg = s[a:b]
        start, end = lsmod.json_literal(seg)
        inner = seg[start + 1:end - 1]
        if not inner.rstrip().endswith('}'):
            raise RuntimeError('语言包结构异常: %s' % ns)
        new_keys = [k for k in payload if ('"%s":' % k) not in inner]
        if not new_keys:
            added[ns] = 0
            continue
        chunk = ','.join(
            json.dumps(k, ensure_ascii=False) + ':' + json.dumps(payload[k], ensure_ascii=False)
            for k in new_keys
        ).replace('\\', '\\\\').replace("'", "\\'")
        body = inner.rstrip()
        lead = '' if body == '{' else ','
        inner = body[:-1] + lead + chunk + '}'
        s = s[:a] + seg[:start + 1] + inner + seg[end - 1:] + s[b:]
        ranges, _ = lsmod.module_ranges(s)
        added[ns] = len(new_keys)
    return s, added, ranges


def patch_display(s, ranges, en_map, zh_map, zh):
    docs_end = min(a for a, _ in ranges.values())
    skip_ids = set(en_map.values()) | set(zh_map.values())
    for mid, (a, b) in ranges.items():
        seg = s[a:b]
        if 'ChineseCNStrings' in seg or 'EnglishStrings' in seg:
            skip_ids.add(mid)
    skip = [ranges[m] for m in skip_ids if m in ranges]

    def skipped(pos):
        return any(a <= pos < b for a, b in skip)

    stats = {'attr': 0, 'multi': 0, 'nav': 0, 'tpl': 0}
    used = set()

    attrs = '|'.join(DISPLAY_ATTRS)
    attrs += r'|\w*Label|\w*Title|\w*Hint|\w*Text|\w*Message|\w*Description|\w*Placeholder|\w*Tooltip'
    pat = re.compile(r'(?P<pre>\b(?:%s):")(?P<val>(?:[^"\\]|\\.)*)"|(?P<pre2>"aria-label":")(?P<val2>(?:[^"\\]|\\.)*)"' % attrs)

    def repl(m):
        if m.start() < docs_end or skipped(m.start()):
            return m.group(0)
        val = m.group('val') if m.group('val') is not None else m.group('val2')
        en = js_unescape(val)
        target = zh.get(en)
        if not target:
            return m.group(0)
        pre = m.group('pre') or m.group('pre2')
        stats['attr'] += 1
        used.add(en)
        return pre + js_escape(target) + '"'

    s = pat.sub(repl, s)

    prefix = s[:docs_end]
    middle = s[docs_end:]
    saved = []
    for idx, (a, b) in enumerate(sorted(skip, key=lambda r: -r[0])):
        aa, bb = a - docs_end, b - docs_end
        if aa < 0:
            continue
        marker = '\u0001%d\u0001' % idx
        saved.append((marker, middle[aa:bb]))
        middle = middle[:aa] + marker + middle[bb:]

    for en, cn in zh.items():
        if ' ' not in en.strip() or len(en) < 5:
            continue
        src, dst = js_escape(en), js_escape(cn)
        for form in ('"%s"' % src, '" %s"' % src, '"%s "' % src):
            if form in middle:
                middle = middle.replace(form, form.replace(src, dst))
                stats['multi'] += 1
                used.add(en)

    for en, cn in NAV_LABELS:
        for tpl in (',"%s"]', ':void 0:"%s"', '?"%s":void 0', '{routeName:"%s"}', 'routeName:"%s"'):
            old = tpl % en
            if old in middle:
                middle = middle.replace(old, tpl % cn)
                stats['nav'] += 1
                used.add(en)

    for old, new in TEMPLATES:
        if old in middle:
            middle = middle.replace(old, new)
            stats['tpl'] += 1

    for marker, orig in saved:
        middle = middle.replace(marker, orig)
    return prefix + middle, stats, used


def apply(install, expect_version=None, backup=True, report_path=None):
    install = lsmod.normalize_root(install)
    target = lsmod.bundle_path(install)
    app_version = lsmod.version(install)
    if expect_version and app_version != expect_version:
        raise SystemExit('版本不符：目标为 %s，期望 %s' % (app_version, expect_version))

    s = io.open(target, encoding='utf-8', errors='replace').read()
    before_hash = hashlib.sha256(s.encode('utf-8')).hexdigest()

    ranges, _ = lsmod.module_ranges(s)
    en_map = lsmod.resolve_lang(s, ranges, 'EnglishStrings')
    zh_map = lsmod.resolve_lang(s, ranges, 'ChineseCNStrings')
    if not en_map or not zh_map:
        raise SystemExit('语言包模块定位失败：该版本打包结构可能变化，需要更新 lsmod.py')

    zh, translations = load_dict(app_version)

    backup_path = None
    if backup:
        bdir = os.path.join(ROOT, '_backup')
        os.makedirs(bdir, exist_ok=True)
        backup_path = os.path.join(bdir, 'main_window.%s.bak' % app_version.replace('+', '_'))
        latest = os.path.join(bdir, 'main_window.js.bak')
        if not os.path.exists(backup_path):
            shutil.copy2(target, backup_path)
        if not os.path.exists(latest):
            shutil.copy2(backup_path, latest)

    s, added, ranges = patch_i18n(s, ranges, zh_map, translations)
    s, stats, used = patch_display(s, ranges, en_map, zh_map, zh)

    io.open(target, 'w', encoding='utf-8', newline='\n').write(s)
    after_hash = hashlib.sha256(s.encode('utf-8')).hexdigest()

    result = {
        'app_version': app_version,
        'install_dir': install,
        'bundle': target,
        'bundle_sha256_before': before_hash,
        'bundle_sha256_after': after_hash,
        'i18n_keys_added': sum(added.values()),
        'i18n_added_detail': added,
        'display': stats,
        'display_replaced_total': sum(stats.values()),
        'unique_strings_used': len(used),
        'dictionary_size': len(zh),
        'backup': backup_path,
    }
    print('目标     :', target)
    print('版本     :', app_version)
    print('已备份   :', backup_path or '(跳过)')
    print('语言包补键:', result['i18n_keys_added'])
    print('界面替换 : %d 处（属性 %d / 整串 %d / 导航 %d / 模板 %d），涉及 %d 条' % (
        result['display_replaced_total'], stats['attr'], stats['multi'], stats['nav'], stats['tpl'], len(used)))
    print('sha256   :', after_hash)
    if report_path:
        io.open(report_path, 'w', encoding='utf-8').write(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def restore(install):
    install = lsmod.normalize_root(install)
    target = lsmod.bundle_path(install)
    app_version = lsmod.version(install)
    bdir = os.path.join(ROOT, '_backup')
    src = os.path.join(bdir, 'main_window.%s.bak' % app_version.replace('+', '_'))
    if not os.path.exists(src):
        src = os.path.join(bdir, 'main_window.js.bak')
    if not os.path.exists(src):
        raise SystemExit('没有找到备份，无法还原')
    shutil.copy2(src, target)
    print('已还原 ->', target, '（来源', os.path.basename(src), '）')


def main():
    args = sys.argv[1:]
    install = None
    expect = None
    report = None
    backup = True
    if '--install' in args:
        install = args[args.index('--install') + 1]
    if '--expect-version' in args:
        expect = args[args.index('--expect-version') + 1]
    if '--json-report' in args:
        report = args[args.index('--json-report') + 1]
    if '--no-backup' in args:
        backup = False

    install = install or lsmod.find_install_dir()
    if '--restore' in args:
        restore(install)
    else:
        apply(install, expect, backup, report)


if __name__ == '__main__':
    main()