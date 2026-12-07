"""译文词典静态校验（CI 的 lint 任务，不下载安装包）。

检查：
1. JSON 合法、同文件内键不重复
2. 占位符守恒：{{x}} / ${x} / <tag /> / %s / %d 数量一致
3. 危险翻译：译文为空、译文与原文完全相同（UI 文案）、译文含未转义控制字符
4. 统计规模
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TRANS = os.path.join(ROOT, 'translations')

PH_RE = [
    re.compile(r'\{\{\s*\w+\s*\}\}'),
    re.compile(r'\$\{\w+\}'),
    re.compile(r'<[A-Za-z][\w-]*\s*/>'),
    re.compile(r'%[sd]'),
]

BRAND_OK = re.compile(r'^(LM Studio|LM Link|LM Studio Hub|GGUF|GGML|MLX|MCP|API|GPU|CPU|RAM|VRAM|'
                      r'CUDA|Vulkan|Metal|OpenAI|Anthropic|Beta|English|Mac / Linux|Windows|N/A|DFlash|DSpark|'
                      r'Parakeet|XRay|RAG|TTS|CLI|WSL|Agent)$')
EXTRA_OK = re.compile(r'\(Beta\)$|^LM Studio [\d.]+ Beta$|^(Enter|Locally|Bearer|REST API v1)$|'
                      r'^(curl |Authorization: Bearer|Bearer \$|Llama\.cpp \(Bionic\))')


def load_pairs(path):
    dups = []
    def hook(pairs):
        seen = set()
        for k, _ in pairs:
            if k in seen:
                dups.append(k)
            seen.add(k)
        return dict(pairs)
    data = json.loads(io.open(path, encoding='utf-8').read(), object_pairs_hook=hook)
    return data, dups


def check_file(path):
    errors, warnings = [], []
    data, dups = load_pairs(path)
    if dups:
        errors.append('duplicate keys: %s' % dups[:5])
    for k, v in data.items():
        if not isinstance(v, str):
            continue
        if not v.strip():
            errors.append('empty translation: %r' % k)
            continue
        if any(ch in v for ch in ('\x00', '\x01', '\u0001')):
            errors.append('control char in %r' % k)
        for pat in PH_RE:
            if len(pat.findall(k)) != len(pat.findall(v)):
                errors.append('placeholder mismatch %r: %r -> %r' % (k, pat.findall(k), pat.findall(v)))
                break
        if v == k and not BRAND_OK.match(k) and not EXTRA_OK.search(k) and re.search(r'[A-Za-z]{3}', k):
            warnings.append('untranslated value: %r' % k)
    return data, errors, warnings


def main():
    if not os.path.isdir(TRANS):
        print('no translations dir:', TRANS)
        sys.exit(1)
    total_keys, files = 0, 0
    all_errors, all_warnings = [], []
    for base, _, names in os.walk(TRANS):
        for name in sorted(names):
            if not name.endswith('.json'):
                continue
            path = os.path.join(base, name)
            files += 1
            data, errors, warnings = check_file(path)
            if name == 'zh_i18n.json':
                total_keys += sum(len(v) for v in data.values() if isinstance(v, dict))
            else:
                total_keys += len(data)
            rel = os.path.relpath(path, ROOT)
            for e in errors:
                all_errors.append('%s: %s' % (rel, e))
            for w in warnings:
                all_warnings.append('%s: %s' % (rel, w))

    print('files=%d keys=%d errors=%d warnings=%d' % (files, total_keys, len(all_errors), len(all_warnings)))
    for e in all_errors[:50]:
        print('ERROR  ', e)
    for w in all_warnings[:30]:
        print('WARN   ', w)
    if all_errors:
        sys.exit(1)


if __name__ == '__main__':
    main()