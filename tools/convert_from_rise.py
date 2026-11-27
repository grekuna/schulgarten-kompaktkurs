"""One-off converter: Rise runtime-data.js -> Markdown content files + assets."""
import re, sys, json, base64, os, shutil, html, unicodedata, urllib.parse
import yaml
from markdownify import markdownify

SRC = sys.argv[1]          # extracted export dir (contains content/)
OUT = sys.argv[2]          # project dir
raw = open(os.path.join(SRC, 'content/runtime-data.js'), encoding='utf-8').read()
data = json.loads(base64.b64decode(re.search(r'"runtime-data.js","([^"]+)"', raw).group(1)))
course = data['course']

# ---------- assets ----------
asset_dir = os.path.join(SRC, 'content/assets')
def decode_disk(n): return re.sub(r'#U([0-9a-fA-F]{4})', lambda m: chr(int(m.group(1), 16)), n)
disk = {unicodedata.normalize('NFC', decode_disk(f)): f for f in os.listdir(asset_dir)}
def slug(s):
    s = unicodedata.normalize('NFC', s)
    for a, b in {'ä':'ae','ö':'oe','ü':'ue','Ä':'Ae','Ö':'Oe','Ü':'Ue','ß':'ss'}.items(): s = s.replace(a, b)
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    stem, ext = os.path.splitext(s)
    stem = re.sub(r'[^a-zA-Z0-9]+', '-', stem).strip('-').lower()
    return stem + ext.lower()
os.makedirs(os.path.join(OUT, 'assets/img'), exist_ok=True)
os.makedirs(os.path.join(OUT, 'assets/files'), exist_ok=True)
used = {}
def asset(media_obj, kind='img'):
    if not media_obj: return None
    if media_obj.get('sourcedFrom') == 'DEFAULT': return None
    cands = [media_obj.get('crushedKey'), media_obj.get('key')]
    for c in cands:
        if not c: continue
        n = unicodedata.normalize('NFC', urllib.parse.unquote(urllib.parse.unquote(c)))
        for name in (n, os.path.basename(n)):
            if name in disk:
                new = slug(name)
                if name not in used:
                    shutil.copy(os.path.join(asset_dir, disk[name]), os.path.join(OUT, 'assets', kind, new))
                    used[name] = new
                return new
    print('MISSING asset', cands, file=sys.stderr); return None
def img(m):
    try: return asset(m['media']['image'])
    except (KeyError, TypeError): return None

# ---------- html -> md ----------
def clean(h):
    if not h: return ''
    h = h.replace('<sup>2</sup>', '²').replace('<sup>3</sup>', '³')
    h = re.sub(r'<br[^>]*>', 'BRTOKEN', h)
    h = re.sub(r'</?span[^>]*>', '', h)
    for _ in range(3):
        h = re.sub(r'(?:\s|&nbsp;|\xa0)+</(em|strong|b|i)>', r'</\1> ', h)
        h = re.sub(r'<(em|strong|b|i)>(?:\s|&nbsp;|\xa0)+', r' <\1>', h)
    h = re.sub(r'</?div[^>]*>', '', h)
    h = re.sub(r'\s(style|data-editor-id|class)="[^"]*"', '', h)
    h = re.sub(r'<p>\s*(&nbsp;)?\s*</p>', '', h)
    md = markdownify(h, heading_style='ATX', bullets='-', strong_em_symbol='*', escape_asterisks=False, escape_underscores=False)
    md = md.replace('\xa0', ' ')
    md = re.sub(r'\s*BRTOKEN\s*', '<br>\n', md)
    md = re.sub(r'[ \t]+\n', '\n', md)
    md = re.sub(r'\n(-|\d+\.) (.*)\n\n(?=(-|\d+\.) )', r'\n\1 \2\n', md)   # tighten lists
    md = re.sub(r'^((?:   )+)(?=\S)', lambda m: ' ' * (len(m.group(1)) // 3 * 4), md, flags=re.M)
    lines, prev = md.split('\n'), None
    for k, ln in enumerate(lines):
        if prev is not None and prev.endswith('<br>') and ln.strip():
            m = re.match(r'^(\s*)((?:\d+\.|-)\s)?', prev)
            lines[k] = ' ' * (len(m.group(1)) + len(m.group(2) or '')) + ln.lstrip()
        prev = lines[k]
    md = '\n'.join(lines)
    md = re.sub(r'\n{3,}', '\n\n', md)
    md = re.sub(r'\*\*[ ]*\*\*', '', md)
    md = re.sub(r'\*\*([«»„“”"]+)\*\*', r'\1', md)
    md = re.sub(r'^(#+ )(.*?)\*\*(.+?)\*\*\s*$', r'\1\2\3', md, flags=re.M)
    return md.strip()
def plain(h):
    h = (h or '').replace('<sup>2</sup>', '²')
    t = re.sub(r'</?(span|strong|em|b|i|u|a)[^>]*>', '', h)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', html.unescape(t)).replace('\xa0', ' ').strip()

# ---------- yaml helpers ----------
class Lit(str): pass
yaml.add_representer(Lit, lambda d, s: d.represent_scalar('tag:yaml.org,2002:str', s, style='|'))
def L(s): return Lit(s) if s and '\n' in s else s
def drop_none(o):
    if isinstance(o, dict): return {k: drop_none(v) for k, v in o.items() if v not in (None, '', [])}
    if isinstance(o, list): return [drop_none(x) for x in o]
    return o
def ydir(name, obj):
    body = yaml.dump(drop_none(obj), allow_unicode=True, sort_keys=False, width=10000, default_flow_style=False)
    return f'::: {name}\n{body.rstrip()}\n:::'
def mdir(name, md): return f'::: {name}\n{md}\n:::'

def vimeo(url):
    url = html.unescape(url)
    m = re.search(r'vimeo\.com/(?:video/)?(\d+)(?:/([0-9a-f]+))?(?:\?h=([0-9a-f]+))?', url)
    if not m: m2 = None
    vid, h1 = m.group(1), m.group(2) or m.group(3)
    if not h1:
        hm = re.search(r'[?&]h=([0-9a-f]+)', url); h1 = hm.group(1) if hm else None
    return f'https://vimeo.com/{vid}' + (f'/{h1}' if h1 else '')

# ---------- blocks ----------
def block(it, ctx):
    t, fam, var = it['type'], it.get('family'), it.get('variant')
    items = it.get('items') or []
    if t == 'divider' and fam == 'continue':
        return ydir('continue', {'label': items[0].get('title', 'Weiter')})
    if t == 'divider': return '---'
    if t == 'text' and fam == 'impact':
        return mdir('note' if var == 'note' else 'highlight', clean(items[0]['paragraph']))
    if t == 'text' and var == 'two column':
        return ydir('columns', {'columns': [L(clean(i['paragraph'])) for i in items]})
    if t == 'text':
        i = items[0]; out = []
        lvl = '##' if var.startswith('heading') else '###'
        if 'heading' in var or var == 'subheading':
            h = plain(i.get('heading'))
            if h: out.append(f'{lvl} {h}')
        if 'paragraph' in var:
            p = clean(i.get('paragraph'))
            if p: out.append(p)
        return '\n\n'.join(out)
    if t == 'list':
        lines = []
        for n, i in enumerate(items, 1):
            p = re.sub(r'\n(?=.)', '\n    ', clean(i['paragraph']))
            lines.append(f'{n}. {p}' if var == 'numbered' else f'- {p}')
        return '\n'.join(lines)
    if t == 'quote':
        i = items[0]
        return ydir('quote', {'text': L(clean(i.get('paragraph'))), 'name': plain(i.get('name')),
                              'avatar': img(i.get('avatar') or {}),
                              'background': img((i.get('background') or {})) if var == 'background' else None})
    if t == 'multimedia' and var == 'attachment':
        a = items[0]['media']['attachment']
        f = asset(a, 'files') if a.get('key') else None
        if not f:
            fn = unicodedata.normalize('NFC', urllib.parse.unquote(a['key']))
            f = asset({'key': fn}, 'files')
        return ydir('download', {'file': f, 'label': os.path.splitext(a.get('originalUrl', f))[0].replace('_', ' ')})
    if t == 'multimedia':
        e = items[0]['media']['embed']; src = e.get('originalUrl') or ''
        if 'iframe' in src:
            s = html.unescape(re.search(r'src="([^"]+)"', src).group(1))
            if 'vimeo' in s:
                return ydir('video', {'vimeo': vimeo(s), 'title': (re.search(r'title="([^"]*)"', src) or [None, None])[1]})
            return ydir('embed', {'src': s, 'height': 800})
        if 'vimeo' in src: return ydir('video', {'vimeo': vimeo(src), 'title': e.get('title')})
        return ydir('embed', {'src': src})
    if t == 'image' and fam == 'gallery':
        cols = {'centered': 1, 'two column': 2, 'three column': 3, 'four column': 4}.get(var, 1)
        if cols == 1 and len(items) > 1:
            return ydir('carousel', {'images': [{'image': img(i), 'caption': L(clean(i.get('caption')))} for i in items]})
        return ydir('gallery', {'columns': cols, 'images': [{'image': img(i), 'caption': L(clean(i.get('caption')))} for i in items]})
    if t == 'image':
        i = items[0]
        return ydir('image-text', {'image': img(i), 'caption': L(clean(i.get('caption'))), 'text': L(clean(i.get('paragraph')))})
    if fam == 'flashcard':
        return ydir('flashcards', {'cards': [{'front': L(clean(i['front'].get('description'))), 'back': L(clean(i['back'].get('description')))} for i in items]})
    if var == 'tabs':
        return ydir('tabs', {'tabs': [{'title': i.get('title'), 'image': img(i), 'text': L(clean(i.get('description')))} for i in items]})
    if var == 'timeline':
        return ydir('timeline', {'entries': [{'date': i.get('date'), 'title': i.get('title'), 'image': img(i), 'text': L(clean(i.get('description')))} for i in items]})
    if var == 'labeledgraphic' and not items:
        return ydir('gallery', {'columns': 1, 'images': [{'image': img(it)}]})
    if var == 'labeledgraphic':
        return ydir('hotspots', {'image': img(it), 'points': [{'x': round(float(i['x']), 1), 'y': round(float(i['y']), 1), 'title': i.get('title'), 'text': L(clean(i.get('description')))} for i in items]})
    if t == 'html':
        return mdir('html', items[0]['srcdoc'].replace('\r\n', '\n').strip())
    print('UNHANDLED', t, fam, var, file=sys.stderr); return ''

os.makedirs(os.path.join(OUT, 'content'), exist_ok=True)
def front(d): return '---\n' + yaml.dump(d, allow_unicode=True, sort_keys=False, width=10000).strip() + '\n---\n\n'

cover = asset(course['coverImage']['media']['image'])
open(os.path.join(OUT, 'content/index.md'), 'w', encoding='utf-8').write(
    front({'title': course['title'], 'author': 'Acker Schweiz', 'cover': cover,
           'accent': course['theme'].get('colorAccent', '#755b8f'), 'start_label': 'Kurs starten'})
    + clean(course['description']) + '\n')

for n, les in enumerate(course['lessons'], 1):
    title = les['title']
    m = re.match(r'^(\S+)\s+(.*?)\s*\((\d+ Min\.)\)\s*$', title)
    emoji, name, dur = (m.group(1), m.group(2), m.group(3)) if m else ('', title, None)
    parts = [b for b in (block(it, n) for it in les['items']) if b]
    fm = {'title': name, 'emoji': emoji, 'duration': dur, 'order': n}
    open(os.path.join(OUT, f'content/teil-{n}.md'), 'w', encoding='utf-8').write(front(drop_none(fm)) + '\n\n'.join(parts) + '\n')
print('assets used', len(used))
