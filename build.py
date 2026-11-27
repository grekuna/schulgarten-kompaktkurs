#!/usr/bin/env python3
"""Baut die statische Website aus content/*.md nach dist/.

Aufruf:  python3 build.py
Abhängigkeiten:  pip install markdown-it-py pyyaml
"""
import html
import os
import re
import shutil
import sys

import yaml
from markdown_it import MarkdownIt

MD = MarkdownIt('commonmark', {'html': True, 'typographer': False}).enable('table').enable('strikethrough')

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, 'content')
THEME = os.path.join(ROOT, 'theme')
ASSETS = os.path.join(ROOT, 'assets')
DIST = os.path.join(ROOT, 'dist')

errors = []


def err(file, msg):
    errors.append(f'{file}: {msg}')


# ---------------------------------------------------------------- parsing

def read_page(path):
    text = open(path, encoding='utf-8').read()
    m = re.match(r'^---\n(.*?)\n---\n(.*)$', text, re.S)
    if not m:
        err(path, 'Front matter (--- ... ---) fehlt')
        return {}, text
    offset = text[:m.start(2)].count('\n')
    return yaml.safe_load(m.group(1)) or {}, '\n' * offset + m.group(2)


def split_blocks(body, file):
    """Teilt den Text in Markdown-Abschnitte und ::: Blöcke."""
    out, buf, cur = [], [], None
    for n, line in enumerate(body.split('\n'), 1):
        opening = re.match(r'^:::\s*([a-z-]+)\s*$', line)
        if cur is None and opening:
            if buf:
                out.append(('md', '\n'.join(buf), n))
                buf = []
            cur = (opening.group(1), n)
        elif cur is not None and re.match(r'^:::\s*$', line):
            out.append((cur[0], '\n'.join(buf), cur[1]))
            buf, cur = [], None
        else:
            buf.append(line)
    if cur is not None:
        err(file, f'Block "::: {cur[0]}" ab Zeile {cur[1]} wird nicht mit ":::" geschlossen')
    if buf:
        out.append(('md', '\n'.join(buf), 0))
    return out


def md(text):
    if not text:
        return ''
    return MD.render(str(text))


def md_inline(text):
    h = md(text)
    return re.sub(r'^<p>(.*)</p>$', r'\1', h.strip(), flags=re.S)


def esc(s):
    return html.escape(str(s or ''), quote=True)


# ---------------------------------------------------------------- block renderers

class Ctx:
    def __init__(self, file, next_page):
        self.file = file
        self.next_page = next_page
        self.uid = 0

    def id(self, prefix):
        self.uid += 1
        return f'{prefix}-{self.uid}'

    def img(self, name, line, cls='', alt=''):
        if not name:
            return ''
        if not os.path.exists(os.path.join(ASSETS, 'img', name)):
            err(self.file, f'Zeile {line}: Bild "{name}" nicht in assets/img/ gefunden')
        return f'<img src="assets/img/{esc(name)}" alt="{esc(alt)}" loading="lazy" class="{cls}">'


def need(data, key, ctx, line, kind):
    if not data or key not in data:
        err(ctx.file, f'Zeile {line}: Block "{kind}" braucht das Feld "{key}"')
        return False
    return True


def r_note(body, ctx, line):
    return f'<aside class="block note">{md(body)}</aside>'


def r_highlight(body, ctx, line):
    return f'<aside class="block highlight">{md(body)}</aside>'


def r_html(body, ctx, line):
    return f'<div class="block raw-html">{body}</div>'


def r_quote(d, ctx, line):
    if not need(d, 'text', ctx, line, 'quote'):
        return ''
    name = f'<cite>{esc(d["name"])}</cite>' if d.get('name') else ''
    if d.get('background'):
        ctx.img(d['background'], line)
        return (f'<figure class="block quote quote-bg" style="background-image:url(\'assets/img/{esc(d["background"])}\')">'
                f'<blockquote>{md(d["text"])}</blockquote>{name}</figure>')
    avatar = ctx.img(d.get('avatar'), line, 'avatar', d.get('name', ''))
    return f'<figure class="block quote">{avatar}<blockquote>{md(d["text"])}</blockquote>{name}</figure>'


def vimeo_src(url):
    m = re.search(r'vimeo\.com/(?:video/)?(\d+)(?:/([0-9a-f]+))?', url)
    if not m:
        return None
    src = f'https://player.vimeo.com/video/{m.group(1)}?dnt=1'
    if m.group(2):
        src += f'&h={m.group(2)}'
    return src


def r_video(d, ctx, line):
    if d and d.get('vimeo'):
        src = vimeo_src(d['vimeo'])
        if not src:
            err(ctx.file, f'Zeile {line}: Vimeo-Link nicht erkannt: {d["vimeo"]}')
            return ''
    elif d and d.get('youtube'):
        m = re.search(r'(?:v=|youtu\.be/|embed/)([\w-]{11})', d['youtube'])
        src = f'https://www.youtube-nocookie.com/embed/{m.group(1)}' if m else ''
    else:
        err(ctx.file, f'Zeile {line}: Block "video" braucht "vimeo" oder "youtube"')
        return ''
    cap = f'<figcaption>{esc(d["caption"])}</figcaption>' if d.get('caption') else ''
    return (f'<figure class="block video"><div class="ratio"><iframe src="{esc(src)}" title="{esc(d.get("title", "Video"))}" '
            f'allow="autoplay; fullscreen; picture-in-picture" allowfullscreen loading="lazy"></iframe></div>{cap}</figure>')


def r_embed(d, ctx, line):
    if not need(d, 'src', ctx, line, 'embed'):
        return ''
    return (f'<div class="block embed"><iframe src="{esc(d["src"])}" style="height:{int(d.get("height", 600))}px" '
            f'loading="lazy" allowfullscreen title="{esc(d.get("title", "Eingebetteter Inhalt"))}"></iframe></div>')


def r_download(d, ctx, line):
    if not need(d, 'file', ctx, line, 'download'):
        return ''
    path = os.path.join(ASSETS, 'files', d['file'])
    size = ''
    if os.path.exists(path):
        size = f'{os.path.getsize(path) / 1e6:.1f} MB'.replace('.', ',')
    else:
        err(ctx.file, f'Zeile {line}: Datei "{d["file"]}" nicht in assets/files/ gefunden')
    ext = os.path.splitext(d['file'])[1][1:].upper()
    return (f'<a class="block download" href="assets/files/{esc(d["file"])}" download>'
            f'<span class="dl-icon">{esc(ext)}</span><span class="dl-text"><strong>{esc(d.get("label", d["file"]))}</strong>'
            f'<small>{esc(size)}</small></span><span class="dl-arrow" aria-hidden="true">↓</span></a>')


def r_gallery(d, ctx, line):
    if not need(d, 'images', ctx, line, 'gallery'):
        return ''
    cols = int(d.get('columns', 1))
    figs = []
    for i in d['images']:
        cap = f'<figcaption>{md(i.get("caption"))}</figcaption>' if i.get('caption') else ''
        figs.append(f'<figure>{ctx.img(i.get("image"), line, "zoom")}{cap}</figure>')
    return f'<div class="block gallery cols-{cols}">{"".join(figs)}</div>'


def r_carousel(d, ctx, line):
    if not need(d, 'images', ctx, line, 'carousel'):
        return ''
    slides = []
    for n, i in enumerate(d['images'], 1):
        cap = f'<figcaption>{md(i.get("caption"))}</figcaption>' if i.get('caption') else ''
        slides.append(f'<figure class="slide">{ctx.img(i.get("image"), line, "zoom")}'
                      f'<span class="count">{n} / {len(d["images"])}</span>{cap}</figure>')
    return ('<div class="block carousel"><div class="track">' + ''.join(slides) + '</div>'
            '<button class="nav prev" aria-label="Vorheriges Bild">‹</button>'
            '<button class="nav next" aria-label="Nächstes Bild">›</button></div>')


def r_image_text(d, ctx, line):
    cap = f'<figcaption>{md(d.get("caption"))}</figcaption>' if d.get('caption') else ''
    return (f'<div class="block image-text"><figure>{ctx.img(d.get("image"), line)}{cap}</figure>'
            f'<div>{md(d.get("text"))}</div></div>')


def r_columns(d, ctx, line):
    if not need(d, 'columns', ctx, line, 'columns'):
        return ''
    return '<div class="block columns">' + ''.join(f'<div>{md(c)}</div>' for c in d['columns']) + '</div>'


def r_flashcards(d, ctx, line):
    if not need(d, 'cards', ctx, line, 'flashcards'):
        return ''
    cards = []
    for c in d['cards']:
        cards.append(f'<button class="card" aria-pressed="false"><span class="face front">{md(c.get("front"))}</span>'
                     f'<span class="face back">{md(c.get("back"))}</span></button>')
    return (f'<div class="block flashcards"><p class="hint">Karte anklicken zum Umdrehen</p>'
            f'<div class="cards">{"".join(cards)}</div></div>')


def r_tabs(d, ctx, line):
    if not need(d, 'tabs', ctx, line, 'tabs'):
        return ''
    gid = ctx.id('tabs')
    btns, panels = [], []
    for n, t in enumerate(d['tabs']):
        sel = 'true' if n == 0 else 'false'
        btns.append(f'<button role="tab" id="{gid}-t{n}" aria-controls="{gid}-p{n}" aria-selected="{sel}">{esc(t.get("title"))}</button>')
        hidden = '' if n == 0 else ' hidden'
        panels.append(f'<div role="tabpanel" id="{gid}-p{n}" aria-labelledby="{gid}-t{n}"{hidden}>'
                      f'{ctx.img(t.get("image"), line)}{md(t.get("text"))}</div>')
    return f'<div class="block tabs"><div role="tablist">{"".join(btns)}</div>{"".join(panels)}</div>'


def r_timeline(d, ctx, line):
    if not need(d, 'entries', ctx, line, 'timeline'):
        return ''
    items = []
    for e in d['entries']:
        items.append(f'<li><span class="date">{esc(e.get("date"))}</span><div class="entry">'
                     f'<h4>{esc(e.get("title"))}</h4>{md(e.get("text"))}{ctx.img(e.get("image"), line, "zoom")}</div></li>')
    return f'<ol class="block timeline">{"".join(items)}</ol>'


def r_hotspots(d, ctx, line):
    if not need(d, 'image', ctx, line, 'hotspots'):
        return ''
    pts = []
    for n, p in enumerate(d.get('points') or [], 1):
        pts.append(f'<button class="spot" style="left:{float(p["x"])}%;top:{float(p["y"])}%" aria-expanded="false" '
                   f'aria-label="{esc(p.get("title"))}">+</button>'
                   f'<div class="pop" hidden><h4>{esc(p.get("title"))}</h4>{md(p.get("text"))}</div>')
    legend = ''.join(f'<details><summary>{esc(p.get("title"))}</summary>{md(p.get("text"))}</details>'
                     for p in d.get('points') or [])
    return (f'<div class="block hotspots"><div class="stage">{ctx.img(d["image"], line)}{"".join(pts)}</div>'
            f'<div class="legend">{legend}</div></div>')


def r_continue(d, ctx, line):
    label = (d or {}).get('label', 'Weiter')
    if not ctx.next_page:
        return ''
    return f'<div class="block continue"><a class="btn" href="{ctx.next_page}">{esc(label)}</a></div>'


RAW = {'note': r_note, 'highlight': r_highlight, 'html': r_html}
YAML = {
    'quote': r_quote, 'video': r_video, 'embed': r_embed, 'download': r_download,
    'gallery': r_gallery, 'carousel': r_carousel, 'image-text': r_image_text, 'columns': r_columns,
    'flashcards': r_flashcards, 'tabs': r_tabs, 'timeline': r_timeline, 'hotspots': r_hotspots,
    'continue': r_continue,
}


def render_body(body, ctx):
    parts = []
    for kind, text, line in split_blocks(body, ctx.file):
        if kind == 'md':
            h = md(text)
            h = re.sub(r'<hr\s*/?>', '<hr class="divider">', h)
            if h.strip():
                parts.append(f'<div class="block text">{h}</div>')
        elif kind in RAW:
            parts.append(RAW[kind](text, ctx, line))
        elif kind in YAML:
            try:
                data = yaml.safe_load(text) or {}
            except yaml.YAMLError as e:
                err(ctx.file, f'Zeile {line}: YAML-Fehler im Block "{kind}": {e}')
                continue
            parts.append(YAML[kind](data, ctx, line))
        else:
            err(ctx.file, f'Zeile {line}: unbekannter Block-Typ "::: {kind}"')
    return '\n'.join(parts)


# ---------------------------------------------------------------- pages

def main():
    course, intro = read_page(os.path.join(CONTENT, 'index.md'))
    lessons = []
    for f in sorted(os.listdir(CONTENT)):
        if f.endswith('.md') and f != 'index.md':
            meta, body = read_page(os.path.join(CONTENT, f))
            if meta.get('draft'):
                continue
            meta['slug'] = f[:-3]
            meta['body'] = body
            meta['file'] = f
            lessons.append(meta)
    lessons.sort(key=lambda l: (l.get('order', 99), l['slug']))

    tpl = open(os.path.join(THEME, 'page.html'), encoding='utf-8').read()

    def nav(active):
        items = []
        for l in lessons:
            cur = ' aria-current="page"' if l['slug'] == active else ''
            dur = f'<small>{esc(l.get("duration"))}</small>' if l.get('duration') else ''
            items.append(f'<li><a href="{l["slug"]}.html"{cur}><span class="emoji">{esc(l.get("emoji", ""))}</span>'
                         f'<span>{esc(l["title"])}{dur}</span></a></li>')
        return '\n'.join(items)

    def page(title, slug, main_html, body_class):
        out = tpl
        repl = {
            '{{course_title}}': esc(course.get('title')),
            '{{page_title}}': esc(title),
            '{{accent}}': esc(course.get('accent', '#755b8f')),
            '{{nav}}': nav(slug),
            '{{main}}': main_html,
            '{{body_class}}': body_class,
            '{{description}}': esc(re.sub(r'\s+', ' ', re.sub(r'[*#\[\]_]', '', intro))[:160].strip()),
        }
        for k, v in repl.items():
            out = out.replace(k, v)
        return out

    if os.path.exists(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)
    shutil.copytree(ASSETS, os.path.join(DIST, 'assets'))
    for f in os.listdir(THEME):
        if f != 'page.html':
            shutil.copy(os.path.join(THEME, f), os.path.join(DIST, f))

    # Startseite
    ctx = Ctx('index.md', None)
    first = f'{lessons[0]["slug"]}.html' if lessons else '#'
    cover = ctx.img(course.get('cover'), 0, 'cover-img')
    lesson_list = ''.join(
        f'<li><a href="{l["slug"]}.html"><span class="emoji">{esc(l.get("emoji", ""))}</span>'
        f'<span>{esc(l["title"])}</span><small>{esc(l.get("duration", ""))}</small></a></li>' for l in lessons)
    home = (f'<section class="cover"><div class="cover-media">{cover}</div><div class="cover-text">'
            f'<p class="eyebrow">{esc(course.get("author", ""))}</p><h1>{esc(course.get("title"))}</h1>'
            f'<a class="btn" href="{first}">{esc(course.get("start_label", "Starten"))}</a></div></section>'
            f'<section class="intro">{render_body(intro, ctx)}<h2>Kursteile</h2><ol class="lesson-list">{lesson_list}</ol></section>')
    open(os.path.join(DIST, 'index.html'), 'w', encoding='utf-8').write(page(course.get('title'), 'index', home, 'home'))

    # Lektionen
    for n, l in enumerate(lessons):
        prev_l = lessons[n - 1] if n > 0 else None
        next_l = lessons[n + 1] if n + 1 < len(lessons) else None
        ctx = Ctx(l['file'], f'{next_l["slug"]}.html' if next_l else None)
        body = render_body(l['body'], ctx)
        head = (f'<header class="lesson-head"><p class="eyebrow">Lektion {n + 1} von {len(lessons)}'
                f'{" · " + esc(l["duration"]) if l.get("duration") else ""}</p>'
                f'<h1><span class="emoji">{esc(l.get("emoji", ""))}</span> {esc(l["title"])}</h1></header>')
        pager = '<nav class="pager">'
        pager += f'<a href="{prev_l["slug"]}.html">‹ {esc(prev_l["title"])}</a>' if prev_l else '<a href="index.html">‹ Übersicht</a>'
        pager += f'<a href="{next_l["slug"]}.html">{esc(next_l["title"])} ›</a>' if next_l else ''
        pager += '</nav>'
        open(os.path.join(DIST, f'{l["slug"]}.html'), 'w', encoding='utf-8').write(
            page(l['title'], l['slug'], head + body + pager, 'lesson'))

    if errors:
        print('Build mit Fehlern:', file=sys.stderr)
        for e in errors:
            print('  - ' + e, file=sys.stderr)
        sys.exit(1)
    print(f'OK: {len(lessons)} Lektionen nach dist/ gebaut.')


if __name__ == '__main__':
    main()
