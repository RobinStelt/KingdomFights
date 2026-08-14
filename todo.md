# TODO: Asset-Auslieferung & optionales HD-Paket

## Ziel

Das Spiel wächst stark bei Bildern und Animationen (aktuell 57 MB in `assets/`,
583 PNGs). Es soll weiterhin ohne Installation direkt im Browser spielbar sein —
mit der Option, ein zusätzliches Paket herunterzuladen, das dauerhaft lokal
gespeichert wird und mehr bzw. hochwertigere Animationen freischaltet.

## Wie man Bilder dauerhaft im Browser speichert

| Weg | Persistenz | Bewertung |
|---|---|---|
| HTTP-Cache (`Cache-Control`) | Browser darf jederzeit löschen | Basis-Assets ✅, Pakete ❌ |
| **Service Worker + Cache API** | Bleibt bis Nutzer löscht; mit `navigator.storage.persist()` vor Aufräum-Aktionen geschützt | **Empfohlen** |
| IndexedDB (Blobs) | Gleiche Quota / Persistenz | Geht, erfordert aber Umbau jedes `img.src` auf Blob-URLs |
| File System Access API (`showDirectoryPicker`) | Echter Ordner auf der Platte, unbegrenzt | Nur Chromium, Nutzer muss Ordner wählen — erst ab mehreren GB sinnvoll |

Speicherplatz ist unkritisch: Chrome gibt einer Origin ~60 % der freien Platte,
Firefox ~10 %. Safari ist der Sonderfall (~1 GB, löscht nach 7 Tagen
Inaktivität) — dagegen hilft `navigator.storage.persist()` bzw. "Zum
Home-Bildschirm hinzufügen".

## Warum Service Worker hier besonders gut passt

Der Loader in `src/render_sprites.js` baut Pfade nach Konvention:

```js
img = new Image(); img.src = Sprites.base + path + '.png';
```

Ein Service Worker fängt genau diesen Request ab — **`render_sprites.js` muss
dafür nicht geändert werden.** Der Download-Button füllt den Cache, danach
werden `assets/buildings/mill/sails_07.png` & Co. lokal serviert. Kein
Cache-Treffer → Request geht normal ins Netz (automatischer Fallback).

Ablauf:

1. Basis-Paket (alle `body.png` + wenige Animationen) kommt normal vom Server.
2. Button "HD-Animationen laden (~43 MB)" → SW lädt die Dateiliste aus
   `manifest.hd.json`, mit Fortschrittsanzeige und Wiederaufnahme nach Abbruch.
3. Nach Erfolg schaltet das Spiel auf das HD-Manifest um; `animFrame()`
   (`src/render_sprites.js`) sieht die zusätzlichen `anim`-Layer und spielt sie.

**Wichtig:** Fehlende Animationen dürfen nicht als 404 auflaufen, sonst feuert
der Renderer pro Frame ins Leere. Welche Layer existieren, entscheidet allein
das geladene Manifest. Ein Gebäude ohne `anim`-Key rendert schon heute korrekt
nur `body.png` — der Mechanismus ist vorhanden.

## Arbeitsschritte

### 1. HTTP-Caching reparieren — ERLEDIGT

`server/server.js` schickte pauschal `cache-control: no-cache` ohne Validator:
der Browser fragte bei jedem Reload nach *und* bekam jedes Mal den ganzen
Body. Jetzt:

- **ETag + Last-Modified** aus `size-mtimeMs` (ein `stat`, kein Lesen der
  Datei). Unveraenderte Dateien kosten einen 304 und null Bytes.
- **`immutable, max-age=1 Jahr`** fuer jede URL mit `?v=` — die Content-Hashes,
  die `build.js` vergibt. Der Browser fragt dafuer gar nicht erst nach.
- `index.html` bleibt `no-cache`: es traegt die Hashes und ist damit das eine
  Dokument, das nie festhaengen darf.
- **Brotli/gzip** fuer HTML, JS, CSS, JSON, SVG ab 1 KB; das Ergebnis wird pro
  Datei zwischengespeichert. Bilder bleiben unkomprimiert — WebP nochmal zu
  deflaten kostet nur CPU.
- `.webp` und `.avif` in der MIME-Tabelle.

Gemessen gegen den laufenden Server:

    index.html          466 KB -> 116 KB (brotli), zweiter Abruf 304
    units/manifest.json  38 KB -> 2,4 KB (brotli)
    Sprite mit ?v=       cache-control: public, max-age=31536000, immutable
    Sprite ohne ?v=      cache-control: public, max-age=0, must-revalidate

Im Browser nach einem Reload: **alle Sprites aus dem Cache, 0 Bytes
uebertragen**, die drei Manifeste je 300 Byte 304-Header statt 53 KB.

### 2. Bildformat auf WebP — ERLEDIGT (verlustfrei)

`tools/convert_webp.py` (Blender, wie `shrink_sheets.py`) spiegelt
`assets/**/*.png` nach `build/webp/**/*.webp`.

    npm run assets:webp              # verlustfrei, q100
    npm run assets:webp -- --q 90    # falls spaeter doch lossy gewuenscht
    npm run assets:webp -- --force   # alles neu

- **`assets/` wird nie geschrieben** — die Renders sind die einzige Kopie. Per
  sha1 gegengeprueft: Quell-PNGs bleiben nach der Konvertierung bit-identisch.
- **Verlustfrei bestaetigt**, nicht angenommen: im Roundtrip weichen sichtbare
  RGB-Werte und Alpha um exakt 0.00000 ab. Die Ersparnis kommt daher, dass
  WebP die RGB-Werte unter `alpha=0` verwirft, die der Canvas ohnehin nie
  sampelt (er komponiert premultipliziert).
- Inkrementell ueber `build/webp/.convert.json` (`st_mtime_ns` + Groesse +
  Qualitaet), inklusive Aufraeumen verwaister WebP.

**Ergebnis: 58,3 MB PNG -> 20,6 MB WebP, 65 % gespart.**

`build.js` liefert die WebP-Dateien aus, faellt ohne `build/webp/` auf die
PNGs zurueck, kopiert nur tatsaechlich geaenderte Dateien und inlined
`window.ASSETS = { ext, v }` (Endung + 605 Content-Hashes, ~31 KB) in
`public/index.html`. `src/render_core.js` baut Pfade ueber den neuen Helper
`assetUrl()`; ohne Build — direkt von der Platte geoeffnet — faellt er auf den
alten PNG-Pfad zurueck.

Verifiziert: `npm test` (alle 5 Stufen bestanden) und eine echte Partie im
Browser, 33 Bilder, alle WebP, alle versioniert, keine Fehler.

**Wichtig fuer den Alltag:** nach jedem `npm run render` bzw. `render:units`
einmal `npm run assets:webp` laufen lassen, sonst liefert der Build die alten
Sprites aus.

### 3. Service Worker + Cache API + Tier-Manifeste

- `manifest.base.json` / `manifest.hd.json` statt eines einzigen
  `assets/buildings/manifest.json`.
- Service Worker registrieren, `navigator.storage.persist()` anfordern.
- UI: Download-Button mit Fortschritt, Groessenangabe, "Paket entfernen".
- `build.js` muss den SW mit ausliefern.

Randnotiz: Durch Schritt 1 und 2 passt der heutige Stand (20,6 MB, davon beim
zweiten Besuch 0 Bytes) bequem ins Basis-Spiel. Das Download-Paket wird erst
fuer den naechsten Wachstumsschritt gebraucht.

### 4. Optional spaeter: File System Access API

Erst relevant, wenn die Assets Richtung mehrere GB gehen.

## Relevante Dateien

- `src/render_core.js` / `src/render_sprites.js` / `src/render_scene_buildings.js`
  — `assetUrl()`, Loader fuer Buildings/Units/Ground, `animFrame()`,
  `drawBuildingSprite()`
- `server/server.js` — statisches Ausliefern, MIME, ETag/304, Kompression
- `build.js` — inlined `src/*.js` + `window.ASSETS`, spiegelt Assets
- `tools/convert_webp.py` (neu) — PNG -> WebP
- `assets/{buildings,units,ground}/manifest.json`
- `tools/blender_buildings.py`, `tools/export_looks.js`, `tools/shrink_sheets.py`
