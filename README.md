# Kompaktkurs: Einfach zum Schulgarten

Statische Website, nachgebaut aus dem Articulate-Rise-Export. Inhalte in Markdown, kein CMS, keine Datenbank.

## Lokal bauen und ansehen

```bash
pip install -r requirements.txt
python3 build.py
cd dist && python3 -m http.server 8000
# dann http://localhost:8000 öffnen
```

## Inhalte ändern

Texte stehen in `content/*.md`. Das Format ist in `CLAUDE.md` beschrieben.
Mit Claude oder einem anderen LLM: Datei öffnen lassen, Änderung beschreiben, danach `python3 build.py`.
In Claude Code wird `CLAUDE.md` automatisch gelesen. Bei anderen Tools: `CLAUDE.md` als Kontext mitgeben.

## Veröffentlichen

**GitHub Pages (empfohlen):** Repository auf GitHub anlegen, Ordnerinhalt pushen.
Unter *Settings → Pages → Source* «GitHub Actions» wählen. Bei jedem Push auf `main` baut
`.github/workflows/deploy.yml` die Seite neu und veröffentlicht sie.

**Netlify oder Cloudflare Pages:** Repository verbinden. Build command `pip install -r requirements.txt && python3 build.py`, Output directory `dist`.

**Ohne Build-Server:** `python3 build.py` lokal ausführen und den Ordner `dist/` auf einen beliebigen Webspace hochladen.

## Ordner

- `content/` Kursinhalte (Markdown)
- `assets/` Bilder, PDFs, Schriften
- `theme/` Layout, CSS, JavaScript
- `build.py` Build-Skript
- `dist/` generierte Website (nicht von Hand bearbeiten)
- `tools/convert_from_rise.py` einmaliger Import aus dem Rise-Export (nur zur Dokumentation)
