"""统计补丁后仍为英文的展示位文案（用于覆盖率报告）。

用法：python scan.py --install <dir> [--json-report out.json] [--limit 50]
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsmod

ATTRS = (r'(?:children|placeholder|title|label|description|tooltip|text|message|hint|header|subtitle|'
         r'displayName|\w*Label|\w*Title|\w*Hint|\w*Text|\w*Message|\w*Description|\w*Placeholder|\w*Tooltip)')

EXCLUDE_RE = [
    r'^[a-z][\w-]*:[A-Za-z0-9._/-]+$',           # i18n key
    r'(Toast|Snack|Visualizer|Playground)', r'— (Modal|Tab|Toast|Confirm|Details|Post-Creation|Snack)',
    r'^Option \d', r'^Input variant', r'^Input .(color|size). variants', r'^Checkbox ',
    r'marked as .default.', r'\.tsx?$|\.ts$|^src/|^lib/', r'^[\'"][a-z]{1,3}[\'"]', r'^\d+ px$',
    r'^(flex|grid|text-|font-|min-|max-|h-|w-|col-|gap-|p-|m-|border|rounded|bg-|opacity|truncate|'
    r'absolute|relative|inline|block)', r'[{}<>]', r'^https?://',
    r'^(Lm[A-Z]\w+|buttonColor\w+|iconButtonSize\w+|inputSize: |radioColor|buttonNone)',
    r'^(speculativeDraft\w+ must|blockingWindows must|tabInstanceIds must|remaining\w+ must)',
    r'^(does not |is not |is required$|must (be|contain|equal))',
    r'^(This is a |Add Toast|Side Toast|Toast / Snack|Toasts|Demo |Multi-step|Step \d|Welcome to 0\.4\.0 — Step|'
    r'Open the 0\.4\.0 onboarding|Show (toast|snack|a pill|the dev|the standalone)|Simulate |Force |'
    r'Button Variants|Color Variants|Size Variants|Existing UI Variants|Theme Components|Card [AB]|'
    r'Dev Palette|Tab Inspector|Chat Tab System|MCP • |Scoped Buttons|Pill Toast|Post Export|Preset (Import|Pull|Publish)|'
    r'Create (Permission Token|Virtual Model)|Manage (Tokens|Permission Tokens)|Model (Download|Guardrails) |'
    r'Plugin Download|Runtime Update|App Update|App Updated|Devices — |Device settings$|How It Works — |'
    r'LM Link (Add Device|How It Works|— Manage)|Token Created|Word Generator|Download Completed — |'
    r'Confirm dialog|Confirmation \+|Confirmation / |Dialog (content|trigger|shown)|Dropdown item|Popover( trigger)?$|'
    r'Multi line$|Single line$|Scaffold|Dev |Dev-only|DevPalette|Force Download|Navigate to onboarding|'
    r'GPU UI Mock|Enable multi-GPU|Opacity opacity|Note: Container|This is what send|Up-to-date row|'
    r'After this run finishes|Finally, ask|Then queue|Paste an SVG|The SVG|Try the next demo|'
    r'WSL packs|A → Z|Z → A|ENGINEERING UI|NEW FEATURE|Q&A$|NEW$|Presets?$|'
    r'\(Beta\)$|^(speculativeDraft|autoFit|blockingWindows)|(Bearer|LM_API_TOKEN)|^Select item \d|'
    r'^(Description as ReactNode|TooltipWrapper|BracketPairColorization|Bang|Tooltip|Category|Grid|List)$|'
    r'^,t\):this\.logger|^Not JSON serializable|^LM Studio [\d.]+ Beta$|^Authorization: )',
]

BRAND = re.compile(r'^(LM Studio|LM Link|LM Studio Hub|GGUF|GGML|MLX|MCP|API|GPU|CPU|RAM|VRAM|CUDA|Vulkan|'
                   r'Metal|OpenAI|Anthropic|Beta|English|Mac / Linux|Windows|N/A|DFlash|DSpark|Parakeet|XRay|'
                   r'RAG|TTS|CLI|WSL|Agent|README|Vision|Reasoning|Tool Use|Embedding|Quantization)$')


def looks_ui(t):
    t = t.strip()
    if not re.search(r'[A-Za-z]', t):
        return False
    if len(t) < 3 or len(t) > 110:
        return False
    if re.search(r'[\u4e00-\u9fff]', t):
        return False
    if re.fullmatch(r'[a-z0-9\-_.:/%]+', t):
        return False
    if re.fullmatch(r'[A-Z0-9_]{2,}', t):
        return False
    if BRAND.match(t):
        return False
    if re.search(r'\(Beta\)$|^Llama\.cpp \(Bionic\)$|-GGUF$|^Llama\d$', t):
        return False
    for pat in EXCLUDE_RE:
        if re.search(pat, t):
            return False
    return True


def scan(install, limit=50):
    install = lsmod.normalize_root(install)
    s = io.open(lsmod.bundle_path(install), encoding='utf-8', errors='replace').read()
    ranges, docs_end = lsmod.module_ranges(s)
    en_map = lsmod.resolve_lang(s, ranges, 'EnglishStrings')
    zh_map = lsmod.resolve_lang(s, ranges, 'ChineseCNStrings')
    skip_ids = set(en_map.values()) | set(zh_map.values())
    for mid, (a, b) in ranges.items():
        seg = s[a:b]
        if 'ChineseCNStrings' in seg or 'EnglishStrings' in seg:
            skip_ids.add(mid)
    skip = [ranges[m] for m in skip_ids if m in ranges]

    pat = re.compile(r'\b%s:"((?:[^"\\]|\\.)*)"' % ATTRS)
    freq = {}
    for m in pat.finditer(s):
        if m.start() < docs_end or any(a <= m.start() < b for a, b in skip):
            continue
        v = m.group(1).replace('\\"', '"')
        if looks_ui(v):
            freq[v] = freq.get(v, 0) + 1
    items = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    return {
        'untranslated_unique': len(items),
        'untranslated_occurrences': sum(c for _, c in items),
        'samples': [{'text': k, 'count': c} for k, c in items[:limit]],
    }


def main():
    args = sys.argv[1:]
    install = args[args.index('--install') + 1] if '--install' in args else lsmod.find_install_dir()
    report = args[args.index('--json-report') + 1] if '--json-report' in args else None
    limit = int(args[args.index('--limit') + 1]) if '--limit' in args else 50
    result = scan(install, limit)
    print('remaining unique :', result['untranslated_unique'])
    print('remaining hits   :', result['untranslated_occurrences'])
    for row in result['samples'][:20]:
        print('  %3d  %s' % (row['count'], row['text']))
    if report:
        io.open(report, 'w', encoding='utf-8').write(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()