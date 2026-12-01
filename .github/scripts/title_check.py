"""Title length rule for every page (SEO): keep <title> short enough to show in full on Google.

Rule (all NEW or CHANGED pages):
  - <title> including " | PANDA COLLECTIONS": aim for 60 characters or less, never more than 70.
  - If a title is too long, shorten in this order: 1) cut the product name to type + model + key spec,
    2) drop the SKU in brackets, 3) drop " | PANDA COLLECTIONS".
  - meta description: 160 characters or less (warning only).
Existing long titles that already rank on Google are kept unchanged on purpose (traffic first). They are
listed in .github/title-baseline.json. A baseline page passes only while its title stays exactly the same;
if its title is edited, the new title must follow the rule.

  python .github/scripts/title_check.py check      # fail if a page breaks the rule
  python .github/scripts/title_check.py baseline   # record the current long titles (run once, not to hide new problems)
"""
import html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / '.github' / 'title-baseline.json'
LEGACY = ROOT / '.github' / 'legacy-pages.json'
TARGET, MAX, DESC_MAX = 60, 70, 160
SKIP_DIRS = {'.git', 'wp-content', 'node_modules'}
TITLE = re.compile(r'<title>(.*?)</title>', re.S)
DESC = re.compile(r'<meta name="description" content="([^"]*)"')


def pages():
    legacy = set(json.loads(LEGACY.read_text(encoding='utf-8'))['pages']) if LEGACY.is_file() else set()
    for f in ROOT.rglob('index.html'):
        rel = f.relative_to(ROOT)
        if SKIP_DIRS & set(rel.parts):
            continue
        url = '/' + '/'.join(rel.parts[:-1]) + ('/' if len(rel.parts) > 1 else '')
        if url in legacy:
            continue
        yield url, f.read_text(encoding='utf-8', errors='replace')


def title_of(s):
    m = TITLE.search(s)
    return html.unescape(re.sub(r'\s+', ' ', m.group(1))).strip() if m else ''


def main(mode):
    if mode == 'baseline':
        base = {u: t for u, s in pages() if len(t := title_of(s)) > MAX}
        BASE.write_text(json.dumps(dict(sorted(base.items())), ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'baseline: {len(base)} existing long titles recorded'); return 0
    base = json.loads(BASE.read_text(encoding='utf-8')) if BASE.is_file() else {}
    errors, warns = [], 0
    for url, s in pages():
        t = title_of(s)
        if not t:
            continue
        if len(t) > MAX and base.get(url) != t:
            errors.append(f'{url}: title {len(t)} characters (max {MAX}, aim {TARGET}): {t}')
        d = DESC.search(s)
        if d and len(html.unescape(d.group(1))) > DESC_MAX and url not in base:
            warns += 1
    for e in errors:
        print('ERROR:', e)
    print(f'titles checked; {len(errors)} too long, {len(base)} grandfathered, {warns} descriptions over {DESC_MAX} characters (warning)')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'check'))
