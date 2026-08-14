# Konzept: Bewohner als sichtbare Einheiten (Anno-Stil)

**Status: Phase 1 umgesetzt.** Siehe Abschnitt "Umsetzung Phase 1" am Ende.

## Ziel

Arbeitskraft ist heute eine reine Zahl (`b.workers`, `p.residents`,
`p.workersFree`) ohne Gegenstück auf der Karte. Ziel: jeder Bewohner ist eine
echte Einheit (`G.units`, wie der heutige `villager`), die im Dorfzentrum
entsteht, untätig durchs Dorf läuft, einem Betrieb zugewiesen werden kann,
dorthin läuft, die Kleidung wechselt und dort sichtbar arbeitet — optional
inklusive Weg zum Lager, wenn ein Rohstoff fehlt.

## Ist-Zustand

- **Wohnraum** (`src/production.js:157-160`): `b.residents` ist ein Float pro
  Haus, wächst/schrumpft stufenlos Richtung `target` je nach Zufriedenheit
  (`production.js:216-230`). Keine 1:1-Entsprechung zu einer Einheit.
- **Betriebspersonal** (`b.workers`, `setWorkers()` in `entities.js:164-172`):
  ebenfalls nur eine Zahl je Gebäude, per Klick/Hotkey verstellt
  (`commands.js:250-258`). `production.js:277` skaliert die Produktionsrate
  linear mit `b.workers / def.workers` — es existiert kein Bewohner, der
  tatsächlich dort steht.
- **Rohstoffe** (`production.js:296-303`): `hasInputs`/`takeInputs` arbeiten
  auf dem gepoolten `p.res` des Spielers. Ein Gebäude "spürt" Mangel nur über
  `b.connected` (Lagernetz erreichbar), nicht über physische Distanz. Es gibt
  also **kein** Konzept von "das Mehl liegt im Lager X und muss dort abgeholt
  werden" — jede angeschlossene Bäckerei hat Mehl sofort, wenn irgendwo im
  Netz welches liegt.
- **Vorhandene Infrastruktur, die wiederverwendbar ist:**
  - Dorfbewohner sind bereits `G.units` mit `order`-State-Machine (`idle`,
    `gather`, `build`, `repair`, `move`, `flee` — `entities.js`,
    `commands.js`).
  - Sie werden bereits im Dorfzentrum erzeugt und laufen zu einem Ziel
    (`spawnPointFor`, `applyRally`, `entities.js:975-1030`).
  - Das Sprite-System kennt bereits pro Tätigkeit eigene Sheets
    (`u.act` = chop/mine/farm/forage/hunt/build, `villagerCell()` in
    `render.js:883-901`) — "Kleidung wechseln" ist strukturell dasselbe wie
    ein neuer `act`-Wert plus neue Sprite-Sheets für die jeweilige Betriebsart
    (z. B. `bakery`).

## Zielbild — Ablauf einer Person

```
Dorfzentrum erzeugt Bewohner
        │
        ▼
   idle (wandert im Dorf umher, wartet auf Zuweisung)
        │  Spieler weist Betrieb zu (statt setWorkers(b, n) per Klick)
        ▼
   walk → Betrieb (Tür-Kachel, wie spawnPointFor)
        │
        ▼
   work (steht am Betrieb, eigenes Outfit/Sheet, zählt als b.workers += 1)
        │  (Phase 2) Input fehlt am Gebäude
        ▼
   walk → nächstes Lager mit Bestand → tragen-Animation zurück → work
```

## Nötige Änderungen — Phase 1 (Laufweg + Kleidung, ohne echtes Holen)

1. **Wohnraum → echte Spawns.** `b.residents`-Wachstum
   (`production.js:216-230`) löst statt eines Float-Inkrements einen
   Spawn-Job im Dorfzentrum aus (analog zur bestehenden Einheiten-Queue,
   `entities.js:906-916`), sobald Kapazität frei ist. Die Float-Rechnung
   bleibt als Kapazitätsgrenze (`popCap`) bestehen, steuert aber Spawns statt
   Anzeige.
2. **Neuer Order-Typ `work`.** In `commands.js`/`entities.js`: Zuweisung
   ersetzt `setWorkers(b, +1)` durch "nimm eine idle Einheit, setze
   `order = { type: 'work', target: b.id }`". Abziehen (`setWorkers(b, -1)`)
   sucht eine Einheit mit `order.target === b.id` und schickt sie auf
   `idle` zurück.
3. **`work`-State im Unit-Update** (`entities.js`, dort wo `gather`/`build`
   behandelt werden): läuft zum Türpunkt des Gebäudes, danach `u.act =
   <betriebsspezifischer Job>`, keine weitere Bewegung, zählt real für
   `b.workers`.
4. **`idle`-Wandern.** Bewohner ohne Zuweisung laufen in Intervallen zu einem
   zufälligen Punkt nahe Dorfzentrum/Wohnhaus statt einfach zu stehen (reiner
   Optikgewinn, kleine Ergänzung im bestehenden `idle`-Zweig,
   `entities.js:868-874`).
5. **Sprites pro Betriebsart.** Neue `act`-Sheets je Berufsgruppe (Bäcker,
   Schmied, …) nach demselben Schema wie die vorhandenen Gather-Sheets;
   Rendering braucht keine neue Logik, nur neue Manifest-Einträge.
6. **UI:** Gebäude-Panel (`ui.js:503`, `render.js:1065`) zeigt weiterhin
   `b.workers / def.workers`, aber "Person +/-" wählt jetzt eine konkrete
   Einheit statt eine Zahl zu erhöhen.

Ergebnis: Bewohner laufen sichtbar durchs Dorf, wechseln am Betrieb die
Kleidung — Rohstoff-Fluss bleibt wie heute (sofort, gepoolt).

## Phase 2 (optional, deutlich größer) — echtes Holen

Damit "holt Mehl vom Lager" mehr ist als eine Animation, müsste die Produktion
selbst physisch werden:

- Gebäude bekommen einen **lokalen Puffer** pro Input (`b.stock.flour`) statt
  direktem Zugriff auf `p.res`.
- Wenn der Puffer leer ist, verlässt eine Arbeitskraft den Posten
  (`order: 'fetch'`), läuft zum nächsten Lager mit Bestand, nimmt eine Ladung,
  läuft zurück, füllt `b.stock` auf, kehrt zu `work` zurück — solange läuft
  in dem Betrieb nichts.
- Betrifft `hasInputs`/`takeInputs`/`rebuildStorageNetwork`
  (`production.js`) grundlegend: aus einem gepoolten Lager wird ein
  Transportnetz mit Wegzeiten. Das ändert das Produktions-Balancing
  spürbar (Engpässe durch Wegzeit statt nur durch Menge) und ist ein
  eigenes Projekt, kein Anhängsel an Phase 1.

**Empfehlung:** Phase 1 zuerst bauen und spielen — sie liefert bereits den
optischen Anno-Effekt. Phase 2 danach separat angehen, falls sich echte
Logistik lohnt.

## Offene Fragen für Phase 1

- **Population-Kachel:** Wie viele idle Bewohner sollen gleichzeitig sichtbar
  im Dorfzentrum-Umkreis herumlaufen dürfen, bevor sie z. B. am Lagerrand
  "verschwinden" (Performance bei großen Dörfern)?
- **Zuweisung:** Weiterhin Klick auf Gebäude + "+1", der sich automatisch die
  nächstgelegene idle Einheit sucht? Oder Drag eines konkreten Bewohners auf
  ein Gebäude?
- **KI-Spieler** (`ai.js:257,338,344`) ruft `setWorkers` direkt auf — muss
  auf denselben neuen Mechanismus umgestellt werden, sonst laufen KI-Dörfer
  weiter mit der alten Abstraktion.

## Umsetzung Phase 1

Umgesetzt, ohne die oben offenen Fragen einzeln abzustimmen — Entscheidungen
sind unten vermerkt, lassen sich aber jederzeit nachjustieren.

- **Echte Spawns:** `production.js`, neue Pass "1b" direkt nach der
  Wohnraum-Berechnung. Sobald `p.residents` (Housing-Zufriedenheits-Zahl,
  unverändert) mehr ergibt als aktuell lebende `freeResident`-Einheiten,
  spawnt am Stadtzentrum **eine** neue Einheit pro Tick (0,25 s) — verhindert,
  dass zehn gleichzeitig fertige Häuser eine Menschenmenge auf einen Schlag
  ausspucken.
- **Kennzeichnung:** neues Feld `u.freeResident` (`entities.js`) unterscheidet
  diese kostenlosen, durch Zufriedenheit gewachsenen Bewohner von bezahlten,
  im Stadtzentrum trainierten `villager`-Einheiten. Nur solange ein
  `freeResident` untätig ist oder in einem Betrieb steht, zählt er nicht
  gegen `popCap` — sobald der Spieler ihn zum Sammeln/Bauen/Kämpfen schickt,
  zählt er wie jede andere Einheit (`recomputePop`).
- **Umherlaufen:** `idleWander()` (`entities.js`) — untätige `freeResident`s
  laufen alle 5–13 s zu einem zufälligen Punkt nahe des Stadtzentrums, Order
  bleibt technisch `idle`.
- **Zuweisung:** `setWorkers(b, n)` (`entities.js`) macht jetzt echte
  Zuweisung statt Zahlenverstellung: holt die nächstgelegenen untätigen
  `freeResident`s, schickt sie mit `order: { type: 'work', target: b.id }`
  zum Betrieb; beim Verkleinern gehen sie zurück auf `idle`. Aufrufer
  (`commands.js` CMD.WORKERS, `ai.js`, `autoStaff`) sind unverändert
  geblieben — nur die Implementierung dahinter hat sich geändert.
  `b.workerIds` (Array echter Unit-IDs) ist die Quelle der Wahrheit,
  `b.workers` bleibt ein aus der Array-Länge abgeleiteter Zähler für allen
  bestehenden Code (UI, Produktionsgeschwindigkeit, KI).
- **Selbstheilend:** `syncWorkerIds(b)` wirft jede Worker-ID raus, deren
  Einheit gestorben ist oder inzwischen einen anderen Befehl bekommen hat
  (z. B. Spieler schickt einen Betriebsarbeiter manuell zum Kämpfen) — läuft
  bei jedem Produktions-Tick und in `setWorkers` selbst.
- **Kleidung/Optik:** neuer Order-Zustand `'work'` (`entities.js`,
  `updateUnit`) lässt die Einheit zum Betrieb laufen und dort stehen bleiben,
  `u.act = 'work'`. Mangels eigener Berufs-Sprites fällt `villagerCell()`
  (`render.js`) dafür auf das vorhandene "build"-Hämmern zurück — sobald
  echte Berufskleidung gerendert wird (siehe Phase-1-Punkt 5 oben), reicht ein
  neuer Manifest-Eintrag `work` je Alter, kein Code muss sich ändern.
- **KI angepasst:** `ai.js` — `aiManageVillagers` lässt `freeResident`s in
  Ruhe (die gehören `aiStaffBuildings`/`setWorkers`, nicht dem
  Sammel-Management), `aiTryBuild` zieht keine aktiv arbeitenden
  Betriebsangestellten mehr für Bauaufträge ab, nur untätige.
- **Geprüft:** `npm test` (alle sechs Stufen, inkl. Determinismus- und
  Speicherstand-Roundtrip) läuft unverändert grün; im echten Client per
  Konsole hochgespult — 16 Bewohner spawnen exakt bis zur Kapazität, laufen
  sichtbar als Menschentraube ums Stadtzentrum, zwei davon liefen nach
  Zuweisung zu einer neuen Holzfällerhütte hin und zurück auf Abzug.

### Bewusst nicht gemacht (aus der Konzeptphase)

- Kein Rohstoff-Holen (Phase 2, siehe oben) — Produktion bleibt gepoolt.
- Kein eigenes Berufs-Sprite je Gewerk — nur der Rückfall-Haken dafür.
- Kein Abbau bestehender `freeResident`-Einheiten bei sinkender
  Zufriedenheit (schrumpfende Städte behalten ihre Bewohner; nur das
  Nachwachsen stoppt).

### Nachbesserung nach erstem Spieltest

Drei Probleme aus dem ersten Durchlauf behoben:

1. **Arbeiter standen sichtbar neben dem Betrieb.** `render.js` überspringt
   jetzt jede Einheit mit `u.act === 'work'` beim Zeichnen (Haupt- und
   Occlusion-Loop) — genau der Moment, in dem `entities.js` diesen Wert setzt,
   ist "angekommen und drinnen" (siehe `work`-Order-Case). Die Einheit bleibt
   simuliert, ist nur nicht mehr gezeichnet.
2. **Untätige standen sich vor dem Stadtzentrum im Weg.** `idleWander()`
   sucht sich jetzt ein zufälliges eigenes Gebäude (nicht mehr immer das
   Stadtzentrum) und einen Punkt 3–12 Felder davon entfernt statt 1,5–5,5 —
   verteilt die Menge über das ganze Dorf statt vor einer Tür zu stapeln.
3. **Bewohner erschienen am Tick, nicht am Klick.** Die automatische
   Pass-1b-Erzeugung in `production.js` ist raus; sie berechnet nur noch
   `p.residentsReady` (gewachsener, aber noch nicht erschienener Wohnraum).
   Ein Klick löst `CMD.SPAWN_RESIDENT` aus (`commands.js` →
   `spawnResident()` in `entities.js`). Die KI ruft `spawnResident()` in
   jedem Denk-Tick direkt auf (kein Netzwerkbefehl nötig, läuft wie
   `queueUnit` deterministisch in der Simulation selbst), sonst blieben ihre
   Betriebe für immer unbesetzt.
   - **Ein Button, nicht zwei:** Der bisherige "Dorfbewohner ausbilden"-Knopf
     (kostet Fleisch, Warteschlange) und der neue Knopf wurden zu einem
     einzigen zusammengelegt. Klick → falls Wohnraum bereit ist, kostenloser
     Sofort-Spawn; sonst automatischer Rückfall auf die alte bezahlte
     Ausbildung. Tooltip und Beschriftung wechseln je nach Zustand
     (`ui.js`, `b.def.trains`-Sonderfall für `'villager'`).

Wieder mit `npm test` (alle sechs Stufen) sowie manuell im Client geprüft:
kein Auto-Spawn über mehrere Minuten Realzeit, ein Klick erzeugt genau einen
Bewohner, ein zugewiesener Arbeiter verschwindet sichtbar sobald er die
Hütte erreicht.
