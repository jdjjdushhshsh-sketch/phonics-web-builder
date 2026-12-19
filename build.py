#!/usr/bin/env python3
"""Build a self-contained phonics HTML from a word-list JSON.

Usage:
  python build.py <words.json> <output.html> [--title "My Word List"] [--no-audio]

words.json format:
  {
    "title": "外研社四上单词表",
    "families": [
      {
        "id": "f01", "name": "短音 a · cat 家", "key": "short a",
        "icon": "🐱", "color": "#6d4aff", "sound": "a 读短音 /æ/",
        "rule": "中文口诀，讲清规律", "extra": "补充提示",
        "words": [
          {"w":"bad","ipa":"/bæd/","g":"not good","ex":"The weather is bad.",
           "e":"😞","p":"b|*a|d"}
        ]
      }
    ]
  }
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
# 兼容两种布局：GitHub 平铺(template.html 同级) 与 本地安装(../assets/template.html)
_TEMPLATE_CANDIDATES = [
    os.path.join(HERE, 'template.html'),
    os.path.join(HERE, '..', 'assets', 'template.html'),
]
TEMPLATE = next((p for p in _TEMPLATE_CANDIDATES if os.path.isfile(p)), _TEMPLATE_CANDIDATES[0])
AUDIO_URL = 'https://dict.youdao.com/dictvoice?audio={}&type=2'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'


def fetch_audio(word, timeout=15):
    """Download real-person pronunciation. Returns (word, data_uri) or (word, None)."""
    variants = [word]
    stripped = re.sub(r'[!！?？.,]', '', word).strip()
    if stripped and stripped not in variants:
        variants.append(stripped)
    if stripped.lower() not in variants:
        variants.append(stripped.lower())

    for query in variants:
        try:
            url = AUDIO_URL.format(urllib.parse.quote(query))
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            if len(raw) > 1200:
                # Youdao sometimes returns WAV. Tag with the correct MIME.
                mime = 'audio/wav' if raw[:4] == b'RIFF' else 'audio/mp3'
                return word, 'data:{};base64,{}'.format(
                    mime, base64.b64encode(raw).decode('ascii'))
        except Exception:
            continue
    return word, None


def download_all(words, workers=4):
    result = {}
    failed = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for word, uri in pool.map(fetch_audio, words):
            if uri:
                result[word] = uri
            else:
                failed.append(word)
    return result, failed


def build(data, audio, title=None):
    with open(TEMPLATE, 'r', encoding='utf-8') as f:
        html = f.read()

    families = data['families']
    words = [w['w'] for fam in families for w in fam['words']]
    n_words = len(words)
    n_fams = len(families)
    doc_title = title or data.get('title', 'Phonics Review Lab')

    # Replace data payloads
    html = html.replace('const FAMILIES=/*__FAMILIES__*/[];',
                        'const FAMILIES=' + json.dumps(families, ensure_ascii=False) + ';')
    html = html.replace('const AUDIO=/*__AUDIO__*/{};',
                        'const AUDIO=' + json.dumps(audio, ensure_ascii=False) + ';')

    # Replace UI placeholders. The template uses __N__ / __F__ tokens so any
    # word count works, including small test lists.
    html = html.replace('__TITLE_NAME__ · __N__ 词 / __F__ 家族',
                        '{} · {} 词 / {} 家族'.format(doc_title, n_words, n_fams))
    html = html.replace('外研社四上单词表 · 164 词 / 16 家族',
                        '{} · {} 词 / {} 家族'.format(doc_title, n_words, n_fams))
    html = html.replace('🔊 真人发音 __N__', '🔊 真人发音 {}'.format(n_words))
    html = html.replace('已掌握 / __N__', '已掌握 / {}'.format(n_words))
    html = html.replace('__N__ 个词按发音规律分组 · 不含人名',
                        '{} 个词按发音规律分组 · 不含人名'.format(n_words))
    html = html.replace('<h2>🏰 __F__ 个拼读家族</h2>',
                        '<h2>🏰 {} 个拼读家族</h2>'.format(n_fams))
    html = html.replace('掌握 60 词或通关 5 个家族',
                        '掌握 {} 词或通关 5 个家族'.format(max(10, round(n_words * 0.4))))
    html = re.sub(r'<title>[^<]*</title>',
                  '<title>{}</title>'.format(doc_title), html, count=1)

    # Scale level thresholds to the word count, keeping them strictly ordered.
    hi = max(3, round(n_words * 0.8))
    mid = max(2, min(hi - 1, round(n_words * 0.53)))
    lo = max(1, min(mid - 1, round(n_words * 0.27)))
    html = re.sub(
        r"function lvOf\(n\)\{if\(n>=\d+\)return'👑 单词大师';if\(n>=\d+\)return'🏅 拼读高手';if\(n>=\d+\)return'🌿 单词小树';return'🌱 单词幼苗'\}",
        "function lvOf(n){{if(n>={hi})return'👑 单词大师';if(n>={mid})return'🏅 拼读高手';if(n>={lo})return'🌿 单词小树';return'🌱 单词幼苗'}}".format(
            hi=hi, mid=mid, lo=lo),
        html)
    return html, words


def validate(html, words, n_fams):
    """Return list of problems. Empty list means pass."""
    problems = []
    script = re.search(r'<script>([\s\S]*)</script>', html)
    if not script:
        return ['no <script> block']
    try:
        # Syntax check via node if available
        import subprocess
        p = subprocess.run(['node', '-e', 'new Function(' + json.dumps(script.group(1)) + ')'],
                           capture_output=True)
        if p.returncode != 0:
            problems.append('JS syntax: ' + p.stderr.decode('utf-8', 'ignore')[:200])
    except FileNotFoundError:
        pass

    m_fam = re.search(r'const FAMILIES=(\[[\s\S]*?\]);', script.group(1))
    m_aud = re.search(r'const AUDIO=(\{[\s\S]*?\});', script.group(1))
    if not m_fam or not m_aud:
        return ['missing FAMILIES or AUDIO']
    fams = json.loads(m_fam.group(1))
    audio = json.loads(m_aud.group(1))
    actual = [w['w'] for fam in fams for w in fam['words']]
    if len(fams) != n_fams:
        problems.append('family count {} != {}'.format(len(fams), n_fams))
    if actual != words:
        problems.append('word list mismatch')
    missing = [w for w in words if w not in audio]
    if missing:
        problems.append('missing audio: ' + ', '.join(missing[:10]))
    extra = [w for w in audio if w not in words]
    if extra:
        problems.append('extra audio: ' + ', '.join(extra[:10]))
    for w, uri in audio.items():
        try:
            raw = base64.b64decode(uri.split(',', 1)[1])
        except Exception:
            problems.append('bad base64: ' + w)
            continue
        if len(raw) < 1200:
            problems.append('tiny audio: ' + w)
        elif raw[:4] == b'RIFF' and 'audio/wav' not in uri:
            problems.append('WAV tagged as mp3: ' + w)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('words_json')
    ap.add_argument('output_html')
    ap.add_argument('--title')
    ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args()

    with open(args.words_json, 'r', encoding='utf-8') as f:
        data = json.load(f)
    families = data['families']
    words = [w['w'] for fam in families for w in fam['words']]
    dupes = sorted({w for w in words if words.count(w) > 1})
    if dupes:
        print('ERROR duplicate words: ' + ', '.join(dupes), file=sys.stderr)
        sys.exit(1)

    if args.no_audio:
        audio = {}
    else:
        print('Downloading {} audio files...'.format(len(words)))
        audio, failed = download_all(words, args.workers)
        if failed:
            print('ERROR audio failed: ' + ', '.join(failed), file=sys.stderr)
            sys.exit(1)

    html, words = build(data, audio, args.title)
    problems = validate(html, words, len(families))
    if problems:
        print('ERROR validation:', file=sys.stderr)
        for p in problems:
            print('  - ' + p, file=sys.stderr)
        sys.exit(1)

    with open(args.output_html, 'w', encoding='utf-8') as f:
        f.write(html)
    size_mb = os.path.getsize(args.output_html) / 1048576
    print('OK: {} ({} words, {} families, {:.2f} MB)'.format(
        args.output_html, len(words), len(families), size_mb))


if __name__ == '__main__':
    main()
