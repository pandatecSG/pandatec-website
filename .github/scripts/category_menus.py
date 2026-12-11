"""Category menus for every product category page (L2 and L3).

Rule: every folder products/<L1>/<L2>/ and products/<L1>/<L2>/<L3>/ that has an
index.html must show
  1. the L2 menu of its L1 (class "subcategory-menu"), and
  2. the L3 menu of its L2 (class "l3-menu") when that L2 has L3 folders.

Menu labels live in .github/category-menu.json. L2 and L3 entries are always kept in A-Z order
(by label); the L1 order is unchanged. The "Explore the range" card grid (class "range-grid") on
category pages is kept in the same A-Z order.
An L2 entry may set "path": "<L1 folder>/<L2 folder>" to list a category under another
L1 while keeping its existing URL (e.g. Electrical Appliances shown under Furniture).
"path" may also be a whole old L1 folder (e.g. "food-service-packaging" listed as an L2 of
Food & Beverage); its own sub-folders then become L3 entries and its URLs stay unchanged.
  python .github/scripts/category_menus.py build   # add new folders to the config and rewrite menus
  python .github/scripts/category_menus.py check   # fail if any category page is missing or has an outdated menu
"""
import html, json, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CONFIG = os.path.join(ROOT, '.github', 'category-menu.json')
PRODUCTS = os.path.join(ROOT, 'products')
START, END = '<!--category-menu-->', '<!--/category-menu-->'
OLD_NAV = re.compile(r'<nav class="(?:subcategory-menu[^"]*|l3-menu|florist-menu)"[^>]*>.*?</nav>', re.S)
BLOCK = re.compile(re.escape(START) + '.*?' + re.escape(END), re.S)


def subdirs(path):
    return sorted(d for d in os.listdir(path) if os.path.isfile(os.path.join(path, d, 'index.html')))


def h1_label(path):
    s = open(os.path.join(path, 'index.html'), encoding='utf-8').read()
    m = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
    return html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip() if m else os.path.basename(path)


def load():
    return json.load(open(CONFIG, encoding='utf-8')) if os.path.isfile(CONFIG) else {}


def path2(l1, c2):
    return c2.get('path', f'{l1}/{c2["slug"]}')


def sync(cfg):
    """Append category folders that are not in the config yet (label taken from the page H1)."""
    added = []
    moved = {c2['path'] for c1 in cfg.values() for c2 in c1['children'] if 'path' in c2}
    for l1 in subdirs(PRODUCTS):
        if l1 in moved:  # an old L1 folder now listed as an L2 of another L1 (URL kept)
            continue
        c1 = cfg.setdefault(l1, {'label': h1_label(os.path.join(PRODUCTS, l1)), 'children': []})
        known = {c['slug'] for c in c1['children']}
        for l2 in subdirs(os.path.join(PRODUCTS, l1)):
            if l2 not in known and f'{l1}/{l2}' not in moved:
                c1['children'].append({'slug': l2, 'label': h1_label(os.path.join(PRODUCTS, l1, l2)), 'children': []}); added.append(f'{l1}/{l2}')
        for c2 in c1['children']:
            p2 = os.path.join(PRODUCTS, *path2(l1, c2).split('/'))
            if not os.path.isdir(p2):
                continue
            known3 = {c['slug'] for c in c2['children']}
            for l3 in subdirs(p2):
                if l3 not in known3:
                    c2['children'].append({'slug': l3, 'label': h1_label(os.path.join(p2, l3))}); added.append(f'{path2(l1, c2)}/{l3}')
    return added


def az(label):
    return re.sub(r'[^0-9a-z]+', ' ', html.unescape(label).casefold()).strip()


def sort_cfg(cfg):
    """Sort every L2 list and L3 list A-Z by label (L1 order unchanged)."""
    for c1 in cfg.values():
        c1['children'].sort(key=lambda c: az(c['label']))
        for c2 in c1['children']:
            if c2.get('children'):
                c2['children'].sort(key=lambda c: az(c['label']))
    return cfg


ARTICLE = re.compile(r'<article class="range-card[^"]*">.*?</article>', re.S)
GRID = re.compile(r'(<div class="range-grid">)(.*?)(</div></div></section>)', re.S)


def card_key(a):
    m = re.search(r'<h3[^>]*>(.*?)</h3>', a, re.S)
    return az(re.sub(r'<[^>]+>', '', m.group(1))) if m else ''


def sort_grid(s):
    def fix(m):
        body = m.group(2)
        cards = ARTICLE.findall(body)
        if len(cards) < 2 or ''.join(cards) != body:
            return m.group(0)  # grid holds other markup too: leave it alone
        return m.group(1) + ''.join(sorted(cards, key=card_key)) + m.group(3)
    return GRID.sub(fix, s)


def grid_pages():
    for root, dirs, files in os.walk(PRODUCTS):
        depth = os.path.relpath(root, PRODUCTS).count(os.sep) + 1
        if root != PRODUCTS and depth <= 2 and 'index.html' in files:
            yield os.path.join(root, 'index.html')


def menu(cfg, l1, l2, l3=None):
    c1 = cfg[l1]
    e = lambda t: html.escape(t, quote=True)
    out = [START, f'<nav class="subcategory-menu" aria-label="{e(c1["label"])} categories"><div class="wrap">']
    for c in c1['children']:
        cur = ' aria-current="page"' if c['slug'] == l2 else ''
        out.append(f'<a href="/products/{path2(l1, c)}/"{cur}>{e(c["label"])}</a>')
    out.append('</div></nav>')
    c2 = next(c for c in c1['children'] if c['slug'] == l2)
    if c2.get('children'):
        out.append(f'<nav class="l3-menu" aria-label="{e(c2["label"])} types"><div class="wrap">')
        cur = '' if l3 else ' aria-current="page"'
        out.append(f'<a href="/products/{path2(l1, c2)}/"{cur}>All {e(c2["label"])}</a>')
        for c in c2['children']:
            cur = ' aria-current="page"' if c['slug'] == l3 else ''
            out.append(f'<a href="/products/{path2(l1, c2)}/{c["slug"]}/"{cur}>{e(c["label"])}</a>')
        out.append('</div></nav>')
    out.append(END)
    return ''.join(out)


def pages(cfg):
    for l1, c1 in cfg.items():
        for c2 in c1['children']:
            base = os.path.join(PRODUCTS, *path2(l1, c2).split('/'))
            yield os.path.join(base, 'index.html'), menu(cfg, l1, c2['slug'])
            for c3 in c2.get('children', []):
                yield os.path.join(base, c3['slug'], 'index.html'), menu(cfg, l1, c2['slug'], c3['slug'])


def apply(s, block):
    if START in s:
        return BLOCK.sub(lambda m: block, s, 1)
    s = OLD_NAV.sub('', s)
    i = s.find('search-strip')
    j = s.find('</section>', i) + len('</section>') if i != -1 else s.find('<main id="main">') + len('<main id="main">')
    return s[:j] + block + s[j:]


def main(mode):
    cfg = load()
    problems = []
    before = json.dumps(cfg)
    if mode == 'build':
        added = sync(cfg)
        sort_cfg(cfg)
        json.dump(cfg, open(CONFIG, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=2)
        for a in added:
            print('added to config:', a)
    else:
        missing = sync(json.loads(json.dumps(cfg)))
        problems += [f'category folder not in .github/category-menu.json: {m}' for m in missing]
        if json.dumps(sort_cfg(json.loads(before))) != before:
            problems.append('category-menu.json: L2/L3 entries are not in A-Z order (run build)')
    changed = 0
    for path, block in pages(cfg):
        if not os.path.isfile(path):
            problems.append(f'config lists a category without a page: {os.path.relpath(path, ROOT)}'); continue
        s = open(path, encoding='utf-8').read()
        t = apply(s, block)
        if t != s:
            if mode == 'build':
                open(path, 'w', encoding='utf-8', newline='').write(t); changed += 1
            else:
                problems.append(f'menu missing or outdated: {os.path.relpath(path, ROOT)}')
    grids = 0
    for path in grid_pages():
        s = open(path, encoding='utf-8').read()
        t = sort_grid(s)
        if t != s:
            if mode == 'build':
                open(path, 'w', encoding='utf-8', newline='').write(t); grids += 1
            else:
                problems.append(f'range-grid cards not A-Z: {os.path.relpath(path, ROOT)}')
    if mode == 'build':
        print('pages updated:', changed, '| range grids sorted:', grids)
    for p in problems:
        print('ERROR:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'check'))
