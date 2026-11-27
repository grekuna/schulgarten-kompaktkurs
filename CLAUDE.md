# Anleitung für LLMs: Inhalte dieser Kurs-Website bearbeiten

Diese Website ist der Kompaktkurs «Einfach zum Schulgarten» von Acker Schweiz.
Alle Inhalte liegen als Markdown in `content/`. Die HTML-Seiten in `dist/` werden daraus gebaut. **Bearbeite nie `dist/`.**

## Dateien

| Datei | Inhalt |
|---|---|
| `content/index.md` | Startseite: Kurstitel, Titelbild, Einleitung |
| `content/teil-1.md`, `teil-2.md`, `teil-3.md` | Je ein Kursteil (eine Seite) |
| `assets/img/` | Bilder (Dateinamen klein, ohne Umlaute und Leerzeichen) |
| `assets/files/` | Downloads (PDF) |
| `theme/` | Layout (`page.html`), Design (`style.css`), Interaktionen (`site.js`) |
| `build.py` | Baut `content/` nach `dist/` |

Ein neuer Kursteil = neue Datei `content/teil-4.md`. Die Reihenfolge bestimmt `order` im Front Matter.
Mit `draft: true` im Front Matter wird eine Seite nicht veröffentlicht.

## Aufbau einer Kursteil-Datei

```markdown
---
title: 'Teil 1: Von der Wiese zum Schulgarten'
emoji: ✏️
duration: 20 Min.
order: 1
---

Normaler Markdown-Text (CommonMark): ## Überschrift, **fett**, *kursiv*, Listen, [Links](https://…).
Ein Zeilenumbruch innerhalb eines Absatzes: <br> am Zeilenende.
Eine Trennlinie: ---

::: note
Markdown-Text in einem Hinweis-Kasten.
:::
```

Spezielle Blöcke beginnen mit `::: name` und enden mit `:::` (je auf eigener Zeile, nicht verschachtelbar).

## Block-Referenz

**Markdown-Inhalt** (zwischen den Markern steht Markdown):

- `::: note` Hinweis-Kasten (heller Hintergrund, Randlinie)
- `::: highlight` Farbiger Kasten, z. B. für «Mini-Challenge»
- `::: html` Rohes HTML, wird unverändert übernommen

**YAML-Inhalt** (zwischen den Markern steht YAML; Textfelder enthalten Markdown; mehrzeiliger Text mit `|-`):

```yaml
::: quote
text: Zitat in Markdown
name: Wer es gesagt hat
background: bild.jpg      # optional: Vollbreite mit Hintergrundbild
avatar: portrait.jpg      # optional: rundes Porträt (statt background)
:::

::: video
vimeo: https://vimeo.com/123456789/abcdef1234   # oder: youtube: https://youtu.be/…
title: Kurzer Titel
:::

::: embed
src: https://forms.office.com/…   # beliebiges iframe, z. B. Umfrage
height: 800
:::

::: download
file: datei.pdf           # liegt in assets/files/
label: Text auf dem Button
:::

::: gallery
columns: 3                # 1 bis 4
images:
- image: kartoffeln.jpg
  caption: '**Kartoffeln** *(Pflanzkartoffeln):* Einfach in die Erde legen.'
:::

::: carousel
images:
- image: bild1.jpg
  caption: Bildlegende
:::

::: image-text
image: logo.png
caption: Bildlegende
text: |-
  **Titel**

  Text neben dem Bild.
:::

::: columns
columns:
- |-
  Text der linken Spalte
- |-
  Text der rechten Spalte
:::

::: flashcards
cards:
- front: |-
    🌞

    Sonne
  back: Text auf der Rückseite.
:::

::: tabs
tabs:
- title: Personal
  image: bild.jpg         # optional
  text: |-
    - Punkt 1
    - Punkt 2
:::

::: timeline
entries:
- date: Januar
  title: Das Gartenjahr beginnt
  image: bild.jpg         # optional
  text: Markdown-Text
:::

::: hotspots
image: garten.jpg
points:                   # x/y in Prozent vom Bild (0 = links/oben)
- x: 58.5
  y: 73.6
  title: Gemüsebeete
  text: Erklärung in Markdown
:::

::: continue
label: WEITER MIT TEIL 2  # Button zur nächsten Seite
:::
```

## Regeln beim Bearbeiten

- Sprache: Deutsch (Schweiz). Kein ß, sondern ss. Anrede in Du-Form. Gendern mit Sternchen wie im bestehenden Text (Schüler*innen).
- Ändere nur, was verlangt ist. Lass Formulierungen, Block-Typen und Reihenfolge sonst unverändert.
- Neue Bilder in `assets/img/` ablegen, Dateinamen nur mit `a-z 0-9 -` und Endung.
- YAML: Text mit Doppelpunkt, `#`, `*` am Anfang oder Anführungszeichen in einfache Anführungszeichen setzen oder `|-` verwenden.
- Nach jeder Änderung `python3 build.py` ausführen. Der Build bricht mit einer klaren Meldung ab (Datei, Zeile), wenn ein Bild fehlt, ein Block nicht geschlossen ist oder YAML fehlerhaft ist. Fehler beheben, bis «OK» erscheint.
