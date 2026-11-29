# LP i18n (9 languages)

Generated files — **do not edit by hand**: `ja/ en/ vi/ id/ ne/ my/ zh/ ko/ tl/index.html`, root `index.html` (language gate), and the language URLs in `sitemap.xml`.

## Rebuild

    python3 i18n/build.py

Python 3 standard library only. The script stops with an error if a placeholder has no value or a language is missing/empty for a key. Commit the regenerated files with the source change.

## Files

- `template.html` — LP markup with `{{key}}` placeholders. Edit layout, CSS, links, prices and scripts here (once, for all languages).
  Build-supplied keys: `{{lang}}`, `{{hreflang_links}}`, `{{lang_options}}`.
- `locales.json` — `{ "key": { "ja": "...", "en": "...", ... } }`. Values may contain HTML (`<span class="accent">`, `<br>`, `&amp;`).
  `en` is the original English copy.
- `gate.html` — root page: saved choice (`localStorage['n3tango.lang']`) → browser language (`navigator.languages`) → otherwise the language picker. Build-supplied: `{{supported_json}}`, `{{hreflang_links}}`, `{{lang_buttons}}`, `{{noscript_links}}`.
- `build.py` — writes all of the above and refreshes `sitemap.xml`.

## Changing copy

1. Edit the key's value for every language in `locales.json` (all 9 are required).
2. New text → add `{{new_key}}` in `template.html` and the key with all 9 languages in `locales.json`.
3. Run `python3 i18n/build.py` and check `en/index.html` with `git diff`.

Rules: keep prices, URLs, product names (the 4 BASE items stay in English) and numbers unchanged. `foot_legal` must start with `特定商取引法に基づく表記` in every language. Only the text in brackets is translated.

## Adding a language

Add the code to `LANGS` and `NATIVE` in `build.py`, add that language to every key in `locales.json`, then rebuild. The gate and the switcher pick it up automatically.
