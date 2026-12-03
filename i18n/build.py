#!/usr/bin/env python3
"""Build the multilingual LP.

  i18n/template.html + i18n/locales.json  ->  <lang>/index.html  (9 languages)
  i18n/buy.html      + i18n/locales.json  ->  <lang>/buy/index.html  (pre-purchase explainer)
  i18n/gate.html                          ->  index.html         (root language gate)
  sitemap.xml                             ->  adds/refreshes the 9 language URLs

Standard library only.  Run from anywhere:  python3 i18n/build.py
"""
import datetime
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = 'https://n3.mimoria.jp'

# Order = order in the switcher, the gate buttons, hreflang and the sitemap.
LANGS = ['ja', 'en', 'vi', 'id', 'ne', 'my', 'zh', 'ko', 'tl']
NATIVE = {
    'ja': '日本語', 'en': 'English', 'vi': 'Tiếng Việt', 'id': 'Bahasa Indonesia',
    'ne': 'नेपाली', 'my': 'မြန်မာဘာသာ', 'zh': '中文', 'ko': '한국어', 'tl': 'Tagalog',
}
# hreflang value per language (zh content is Simplified Chinese; hreflang "zh" serves all Chinese locales).
HREFLANG = {l: l for l in LANGS}
LEGAL_NAME = '特定商取引法に基づく表記'  # Japanese statute name: kept verbatim in every language

PH = re.compile(r'\{\{([a-zA-Z0-9_]+)\}\}')


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def fill(tpl, values, where):
    missing = sorted({k for k in PH.findall(tpl) if k not in values})
    if missing:
        sys.exit(f'{where}: no value for placeholder(s): {", ".join(missing)}')
    out = PH.sub(lambda m: values[m.group(1)], tpl)
    left = PH.findall(out)
    if left:
        sys.exit(f'{where}: unresolved placeholder(s) after fill: {left}')
    return out


def hreflang_links():
    lines = [f'<link rel="alternate" hreflang="{HREFLANG[l]}" href="{SITE}/{l}/">' for l in LANGS]
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}/">')
    return '\n'.join(lines)


def check_locales(loc):
    errors = []
    for key, per in loc.items():
        for l in LANGS:
            if not isinstance(per.get(l), str) or not per[l].strip():
                errors.append(f'{key}: missing/empty "{l}"')
    for l in LANGS:
        legal = loc.get('foot_legal', {}).get(l, '')
        if not legal.startswith(LEGAL_NAME):
            errors.append(f'foot_legal[{l}] must start with {LEGAL_NAME}')
    if errors:
        sys.exit('locales.json problems:\n  ' + '\n  '.join(errors))


# Attribute-context keys are escaped for quotes; *title keys go into <title> (no quote escaping);
# everything else is an HTML fragment.
ATTR_KEYS = {'meta_desc', 'og_title', 'og_desc', 'lang_switch_label', 'buy_meta_desc'}
TITLE_KEYS = {'title', 'buy_title'}


def page_values(loc, l):
    vals = {}
    for key, per in loc.items():
        v = per[l]
        if key in TITLE_KEYS:
            v = html.escape(html.unescape(v), quote=False)
        elif key in ATTR_KEYS:
            v = html.escape(html.unescape(v), quote=True)
        vals[key] = v
    vals['lang'] = l
    vals['hreflang_links'] = hreflang_links()
    vals['lang_options'] = '\n'.join(
        f'    <option value="{o}" lang="{o}"{" selected" if o == l else ""}>{NATIVE[o]}</option>'
        for o in LANGS)
    return vals


def build_pages(loc):
    tpl = read(os.path.join(HERE, 'template.html'))
    for l in LANGS:
        write(os.path.join(ROOT, l, 'index.html'), fill(tpl, page_values(loc, l), f'template[{l}]'))
        print(f'wrote {l}/index.html')


def build_buy(loc):
    """Pre-purchase explainer: i18n/buy.html -> <lang>/buy/index.html."""
    tpl = read(os.path.join(HERE, 'buy.html'))
    for l in LANGS:
        write(os.path.join(ROOT, l, 'buy', 'index.html'), fill(tpl, page_values(loc, l), f'buy[{l}]'))
        print(f'wrote {l}/buy/index.html')


def build_gate():
    tpl = read(os.path.join(HERE, 'gate.html'))
    vals = {
        'supported_json': json.dumps(LANGS),
        'hreflang_links': hreflang_links(),
        'lang_buttons': '\n'.join(
            f'    <li><a href="/{l}/" data-lang="{l}" lang="{l}" hreflang="{HREFLANG[l]}">{NATIVE[l]}</a></li>'
            for l in LANGS),
        'noscript_links': ' '.join(f'<a href="/{l}/" lang="{l}">{NATIVE[l]}</a>' for l in LANGS),
    }
    write(os.path.join(ROOT, 'index.html'), fill(tpl, vals, 'gate'))
    print('wrote index.html (language gate)')


def update_sitemap():
    path = os.path.join(ROOT, 'sitemap.xml')
    xml = read(path)
    today = datetime.date.today().isoformat()
    # Drop any previous language entries, then insert fresh ones right after the root URL.
    lang_re = '|'.join(LANGS)
    xml = re.sub(rf'[ \t]*<url><loc>{re.escape(SITE)}/(?:{lang_re})/</loc>.*?</url>\n', '', xml)
    # The root is now the language gate: refresh its lastmod too.
    xml = re.sub(rf'(<url><loc>{re.escape(SITE)}/</loc><lastmod>)[^<]*(</lastmod>)', rf'\g<1>{today}\g<2>', xml)
    root_entry = re.search(rf'[ \t]*<url><loc>{re.escape(SITE)}/</loc>.*?</url>\n', xml)
    block = ''.join(f'  <url><loc>{SITE}/{l}/</loc><lastmod>{today}</lastmod></url>\n' for l in LANGS)
    if root_entry:
        xml = xml[:root_entry.end()] + block + xml[root_entry.end():]
    else:
        xml = xml.replace('</urlset>', block + '</urlset>')
    write(path, xml)
    print(f'updated sitemap.xml ({len(LANGS)} language URLs, lastmod {today})')


def main():
    loc = json.loads(read(os.path.join(HERE, 'locales.json')))
    check_locales(loc)
    build_pages(loc)
    build_buy(loc)
    build_gate()
    update_sitemap()


if __name__ == '__main__':
    main()
