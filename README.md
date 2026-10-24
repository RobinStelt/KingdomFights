# Age of Kingdoms

Ein Echtzeit-Strategiespiel im Stil von *Age of Empires II* — im Browser, ohne
Abhängigkeiten im Client, mit Einzelspieler gegen Bots und **Lockstep-Multiplayer**
über einen eigenen Node-Server.

```bash
npm install
npm start           # baut den Client und startet den Server auf http://localhost:8080
```

Mitspieler öffnen dieselbe Adresse, gehen auf **Beitreten** und geben den
fünfstelligen Code des Hosts ein.

## Inhalt

Ein Aufbauspiel mit Produktionsketten im Geist von *Anno*, in der Bedienung und
im Kampf an *Age of Empires II* angelehnt.

- **98 Gebäude** in acht Kategorien, von der Jägerhütte bis zur Kathedrale
- **43 Waren** in vier Stufen: Rohstoffe → Verarbeitetes → Fertigwaren → Münzen
- **8 Zeitalter** von der Steinzeit bis zur Imperialzeit, jedes mit eigenen
  Anforderungen an Waren, Bevölkerung und Bauwerke
- **38 Technologien** mit Voraussetzungen, erforscht in Schule, Bibliothek,
  Universität, Schmiede, Burg, Kloster, Werft und Markt
- **Fünf Bevölkerungsschichten** (Nomaden → Siedler → Bürger → Kaufleute →
  Patrizier) mit eigenen Bedürfnissen; erfüllte Bedürfnisse bringen Steuern
- **Wasser**: Küsten, Seen und Strände auf jeder Karte, sieben Schiffstypen,
  Häfen, Werften, Fischerei, Kontore und Leuchttürme
- **Straßen und Brücken** als Kacheln, gezogen statt gesetzt: schnellere
  Wege und 10 % mehr Leistung für angebundene Betriebe
- 21 Einheitentypen, KI-Gegner in drei Stufen, Lockstep-Multiplayer für 2–4
  Spieler mit Beitrittscode und Desync-Erkennung

### Blender finden

Die Render-Skripte rufen Blender nicht mehr direkt auf, sondern über
`tools/blender.js`. Das sucht in dieser Reihenfolge: `$BLENDER`, dann den PATH,
dann die üblichen Installationsorte (unter Windows die neueste Version zuerst).
Findet es nichts, bricht es mit einer Meldung ab.

```bash
npm run render:all        # Gebäude, Figuren, Requisiten, Boden, dann WebP
BLENDER="C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" npm run render:world
```

Der Umweg hat einen konkreten Grund. Vorher stand überall ein nacktes
`blender`, das nur mit passendem PATH funktioniert. Auf einer Maschine ohne
scheiterte `npm run assets:webp` still, der Build meldete daraufhin brav
`0 neu geschrieben` und lieferte die **vorherigen** WebP-Dateien aus — frisch
gerenderte Grafik kam also nie im Browser an. Ein fehlendes Werkzeug muss laut
scheitern.

### Etwas in Blender ansehen

```bash
npm run show -- knight            # Reiter samt Pferd
npm run show -- villager chop 4   # Dorfbewohner, Bewegung, Epoche
npm run show -- militia attack    # Fußtruppe
npm run show -- deer dead         # Tier, Zustand
npm run show -- trebuchet attack  # Belagerungsgerät
npm run show -- galley walk       # Schiff
npm run show -- mill              # Gebäude, mit seinen bewegten Ebenen
npm run show -- tree 2            # Requisite, nach Variante
```

Öffnet Blender mit genau der Szene, aus der das Sprite entsteht — gleiche
Beleuchtung, Kamera auf der Iso-Achse des Spiels, nichts gerendert. Man sieht
also auch die Teile, die im fertigen Bild hinter etwas anderem verschwinden.
Das zweite Argument ist die Bewegung oder Variante, das dritte die Epoche, wo
das zutrifft.

`npm run show:blend -- knight --blend datei.blend` schreibt dieselbe Szene in
eine Datei, statt sie offen zu lassen.

### Gebäude kommen aus Blender

Die Gebäude sind keine gezeichneten Sprites, sondern 3D-Modelle, die
`tools/blender_buildings.py` prozedural aufbaut und headless in isometrische
PNGs rendert:

```bash
npm run render        # braucht Blender im PATH (getestet mit 5.2 LTS)
```

Der Gebäudekatalog in `src/` bleibt die einzige Quelle: `tools/export_looks.js`
reicht ihn als JSON an Blender weiter, sodass ein neu eingetragenes Gebäude
nicht stillschweigend ohne Modell bleibt. Die Kamera bildet **exakt** die
Projektion des Spiels ab (orthografisch, Euler 60°/0/45°, Geometrie auf
X = Spiel-x, Y = −Spiel-y), damit die Sprites im Kachelraster sitzen: ein
Weltmaß entspricht 45,2548 px auf beiden Bildschirmachsen und 39,1918 px Höhe
je Z-Einheit. Die Rahmung kommt aus der gemessenen Bounding-Box, nicht aus
geschätzten Höhen — sonst ragen Kirchtürme und Mühlenflügel aus dem Bild.

Materialien sind prozedural: Steinlagen, Dachziegelreihen, Reetstränge,
Holzmaserung, jeweils mit Relief. Dazu bekommt jedes Gebäude charakteristisches
Beiwerk an der Tür — **Mehlsäcke vor der Bäckerei**, Holzstapel am Sägewerk,
Fässer vor der Brauerei, Erzhaufen und Karren am Bergwerk, Trockengestelle an
der Fischerhütte, Amboss und Kohlenhaufen bei der Schmiede.

### Dorfbewohner kommen ebenfalls aus Blender

`tools/blender_villager.py` modelliert die Figur bei **1,74 m**, animiert sie
und rendert sie erst dann auf Sprite-Größe herunter:

```bash
npm run render:units
```

Klein zu modellieren würde nur die Schattierung wegwerfen, die den Verkleinerer
überlebt: bei vierfachem Supersampling wird aus einer Naht, die ein Drittel
Pixel breit ist, ein Tonwertunterschied — und genau der lässt eine 24-px-Figur
wie einen Menschen aussehen statt wie einen farbigen Keil.

**Die Kleidung folgt der einzigen neolithischen Garderobe, die erhalten ist**,
der des Mannes vom Hauslabjoch: Bärenfellkappe mit Kinnriemen, ein aus hellen
und dunklen Ziegenfellen zusammengenähter Mantel, Gürtel mit Beutel, getrennte
Beinlinge mit Kniebändern, Lendenschurz, breite Fellschuhe. Kein Gewebe — das
gab es hier noch nicht; das einzige Textil ist geflochtener Bast.

**Acht Garderoben.** Skelett und Bewegungstabellen bleiben über alle Epochen
gleich; was wechselt, ist was er trägt und was er in der Hand hält. Der
Dorfbewohner kleidet sich nach der Epoche seines Spielers:

| Epoche | Kleidung | Werkzeug |
|---|---|---|
| Steinzeit | Ziegenfellmantel, Bärenfellkappe, Fellschuhe | geschliffene Steinklinge in der Geweihmuffe |
| Bronzezeit | Wollkilt und Mantel über bloßer Brust, Florkappe (Borum Eshøj) | gegossener Bronze-Absatzbeil |
| Eisenzeit | Thorsberg-Tunika mit engen Ärmeln, Wollköperhose | Eisenkopf mit Öhr auf längerem Stiel |
| Dunkle Zeit | knielange Wolltunika, Wadenwickel, schlichte Gugel | Eisen |
| Feudalzeit | Cotte, Beinlinge, Leinenhaube unterm Kinn gebunden | Stahl |
| Ritterzeit | kürzere Cotte, Gugel mit Sendelbinde, Wendeschuhe | Stahl |
| Renaissance | Wams, Kniebundhose, flache Kappe | Stahl |
| Imperialzeit | Leinenkittel über Weste, Strümpfe, Schnallenschuhe, runder Hut | Stahl |

Das Beil ist nicht dreimal dasselbe in anderer Farbe: die Steinklinge steckt in
einer Geweihmuffe — dem Stoßdämpfer, der sie am Zerspringen hindert —, das
Bronzebeil ist ein einteilig gegossenes Absatzbeil mit Randleisten, und erst
das geöhrte Eisenbeil, durch das der Stiel hindurchgeht, verträgt einen langen
Stiel und einen richtigen Schwung.

**Neun Bewegungen**, jede als eigenes Sheet: `chop`, `mine`, `farm`, `forage`,
`hunt`, `build`, `walk`, `stand`, `idle`. Jede ist eine kleine Tabelle von
Schlüsselbildern — wo die Hände das Werkzeug halten, wie weit der Rumpf über
die Arbeit kippt, wie die Knie nachgeben, wo die Füße stehen — dazwischen wird
mit Smoothstep interpoliert. Defaults füllen alles, was eine Aktion nicht
erwähnt, sodass eine Tabelle nur beschreibt, was sich wirklich bewegt. Die Arme
werden nicht Bild für Bild gestellt, sondern folgen per Zwei-Knochen-IK dem
Griff; von Hand gesetzte Schulterwinkel rutschen nach zwei Bildern vom Stiel.

Die Werkzeuge sind das, was diese Epoche wirklich hatte, kein verkleinertes
Stahlgerät: geschliffenes Steinbeil in der Geweihmuffe, **Antlerhacke aus einem
abgeworfenen Rothirschgeweih**, dem bis auf eine Sprosse alles abgetrennt wurde
(das Werkzeug, das in Grime's Graves tatsächlich die Kreide schnitt), ein
Dechsel aus Stein für die Bodenbearbeitung, ein feuersteinbewehrter Stoßspeer,
ein Holzschlegel zum Pfähletreiben und ein Bastkorb an der Hüfte fürs Sammeln.

**Der Hieb folgt den Fällversuchen im Draved-Wald**: eine geschliffene
Steinklinge zerspringt, wenn man sie schwingt wie ein Stahlbeil. Der Schlag ist
deshalb kurz und schnell, aus Ellbogen und Handgelenk, und beißt eine schmale
Kerbe tief am Stamm. Das Beil geht in dieser Animation nie über den Kopf.

Zwei Dinge, die beim Bauen nicht offensichtlich waren:

- **Exakt seitliche Ausrichtung geht nicht.** In der 2:1-Projektion zeigt die
  Schulterachse dann senkrecht nach oben — der Mann rendert als hochkant
  stehendes Brett mit dem Gesicht hinter der eigenen Wange. Wie jedes
  Iso-Spiel dreht der Renderer ihn ein Drittel zur Kamera zurück.
- **Ein Sheet, ein Render.** Die Kamera ist orthografisch, also landet eine um
  ganze Pixel verschobene Kopie exakt in ihrer Zelle. Spalten sind die
  Einzelbilder eines Hiebs, Zeilen die zwei Blickrichtungen; ein zweites Sheet
  markiert per Holdout-Maske die Teile, die die Spielerfarbe tragen, sodass
  dieselbe Figur allen Spielern dient.

Fehlt das Sheet, zeichnet das Canvas weiter die Vektorfigur — beide Wege sind
austauschbar. `stand` und `idle` laufen über die Wanduhr statt über `u.anim`:
die Simulation zählt `u.anim` nur beim Arbeiten und Gehen hoch, ein Stehender
würde sonst auf einem Einzelbild einfrieren.

**Die Figur besteht aus keinem einzigen Kasten.** Alles unterhalb der Werkzeuge
ist geloftet: Ellipsen-Ringe entlang einer Kurve, zu einem Schlauch verschweißt,
weich schattiert, an den Enden mit Viertelkreis-Kappen geschlossen — damit ein
Arm rund ausläuft statt mit einem Deckel. Dieselbe Grundform trägt Arme, Beine,
Rumpf, Hals, Finger und den Leisten eines Schuhs. Der Schuh ist gebaut wie ein
Schuh: ein Leisten, der am Ballen breiter wird, in der Taille einzieht, über den
Zehen rundet und vorn leicht aufbiegt, mit eigener Sohle darunter und einem
Bund um den Knöchel. Die Mantelbahnen sind gekrümmte Flicken auf denselben
Ringen — ein flacher Streifen auf einem runden Körper liest sich als Brett.

Ein Fehler kam dreimal wieder: eine Haarkugel so groß wie der Schädel
verschluckt den ganzen Kopf, eine Kappe darüber verschluckt die Haare, und
später schluckten Gugel und Leinenhaube das Gesicht. Die Teile müssen
ineinander verschachtelt und nach hinten versetzt sein, nicht einfach
übereinander gelegt. Und ein Schlauch schließt oben mit einer Halbkugel *seines eigenen
Radius*: die 17 cm breite Kuppel auf den Schultern hatte den Kopf innen drin.

Zum Weiterarbeiten an der Figur:

```bash
npm run preview:unit -- mine 4            # Bewegung + Epoche, bei 130 px/m
npm run preview:unit -- mine 4 --measure  # Weltmaße jedes Teils, sortiert
npm run preview:unit -- mine 4 --blend    # .blend der Figur zum Öffnen
```

Die Großansicht ist kein Luxus. Bei 24 px versteckt sich alles: ein doppelt so
breit gebauter Rumpf, ein mit dem Kragen verschmolzener Kopf, ein Mantel, der
als Kiste liest — jeder dieser Fehler kam durch den Blick aufs echte Sheet
durch und zeigte sich erst bei 130 px pro Meter. `--measure` gibt es aus dem
gleichen Grund: die Box-Helfer nehmen *halbe* Kantenlängen, eine Zahl, die wie
eine Breite aussieht, ist die doppelte.

Die Mühle ist von Hand modelliert statt aus dem Formenbaukasten: ein
niederländischer Galerieholländer mit achteckigem, sich verjüngendem Turm über
steinernem Sockel, umlaufender Galerie samt Aufgang, reetgedeckter Kappe in
Bootsform und Steert zum Kreuzen. Türen sind echte Aussparungen mit Gewänden
und Sturz, nicht aufgemalt, und sitzen auf der Seite, die die Kamera sieht —
man soll erkennen, wo jemand hineingeht.

**Zwei Ebenen bewegen sich.** Das Flügelkreuz (16 Bilder) und ein Müller, der
Säcke vom Karren zur Tür schleppt und zurückgeht (20 Bilder), werden getrennt
vom Baukörper gerendert — gleiche Kamera, gleicher Ausschnitt, transparenter
Hintergrund. Der Client legt sie mit einem simplen `drawImage` auf denselben
Ankerpunkt. Weil das Kreuz vierzählig symmetrisch ist, genügen 16 Bilder über
90°, damit die Drehung nahtlos läuft. Jede Mühle bekommt einen eigenen
Phasenversatz, sonst drehen sich alle im Gleichschritt.

Das Canvas zeichnet weiterhin darüber, was ein Standbild nicht kann: Rauch,
Dampf, Goldglanz, Belegschaftskästchen, Zustandspunkt, Lebensbalken, Auswahl
und die Spielerfarbe. Fehlen die Sprites (frisches Checkout ohne Render), fällt
der Renderer auf die prozeduralen Formen zurück — das Spiel läuft trotzdem.

### Die Armeen stehen auf demselben Menschen

`tools/blender_soldiers.py` baut die Figur nicht neu. Skelett, geloftete
Gliedmaßen, Schuhe, Kopf und die Arm-IK kommen aus `blender_villager`; ein
Soldat ist derselbe Mann in der Rüstung seiner Zeit, und **die Waffe bestimmt,
wie er sich bewegt**:

| Einheit | Rüstung | Waffe | Bewegung |
|---|---|---|---|
| Miliz | Gambeson, Spangenhelm mit Nasal, Rundschild | Kurzschwert | Hieb über die Schulter |
| Speerträger | Gambeson, Spangenhelm, Rundschild | Speer | zweihändiger Stoß |
| Bogenschütze | Gugel, keine Rüstung | Stabbogen | ausziehen, halten, lösen |
| Plänkler | ungerüstet, Faustschild | Wurfspeer | ausholen und werfen |
| Langschwertkämpfer | Kettenhemd über der Cotte, Eisenhut | Anderthalbhänder | Hieb |
| Pikenier | Brigantine, Eisenhut | Pike | Stoß |
| Armbrustschütze | Brigantine, Eisenhut | Armbrust | schießen, senken, spannen |

Jede Einheit trägt die Epoche, in der sie freigeschaltet wird — die Miliz gibt
es ab der Eisenzeit, den Armbrustschützen ab der Ritterzeit —, deshalb gibt es
nichts zu interpolieren.

Die Rüstung liegt **über** dem Gewand, sie ersetzt es nicht: der Gambeson ist
ein gestepptes Wams mit abgenähten Bahnen, das Kettenhemd hängt als eigene
Lage über der Cotte, die Brigantine verrät sich durch die Nietreihen ihrer
innen aufgenieteten Platten. Als drei flache Farben wäre genau das weg, was sie
bei 24 px unterscheidet.

**Die Angriffsphase kostet keinen einzigen neuen Zustand.** Sie kommt aus
`u.cooldown`, das die Simulation ohnehin führt: bei jedem Schlag auf die
Kadenz der Einheit zurückgesetzt und bis zum nächsten heruntergezählt. Der Hieb
landet damit exakt dann, wenn auch der Schaden fällt — und es gibt nichts, was
zwischen zwei Clients auseinanderlaufen könnte.

Kavallerie, Belagerungsgerät und Schiffe zeichnet weiterhin das Canvas.

### Tiere und Kavallerie

`tools/blender_beasts.py` benutzt denselben Werkzeugkasten: ein Vierbeiner ist
dieselbe Loft-Primitive noch viermal — ein Fass für den Rumpf, ein Hals, der
dort dicker wird, wo er die Brust verlässt, und Beine, die vom schweren
Oberschenkel zum dünnen Röhrbein über dem Huf auslaufen.

Die vier Arten sind nicht eine Form in vier Farben. Das **Schaf** ist ein Vlies
mit kleinem dunklem Kopf und Schlappohren, ohne Wolle unterhalb der Knie. Das
**Wildschwein** trägt seine Masse über den Schultern, fällt zum Hinterteil ab
und hat Borstenkamm und Hauer. Der **Rothirsch** ist langbeinig und leicht
gebaut, mit Geweih und hellem Spiegel. Das **Pferd** ist länger und tiefer in
der Brust, mit Mähne und echtem Schweifhaar statt eines Stummels.

Der Gang ist ein **Kreuzgang** — Vorderbein und diagonales Hinterbein zusammen
—, weil alle vier das tatsächlich so machen; ein falscher Gang liest sich bei
24 px als Hinken.

**Reiter und Pferd sind ein Sheet.** Der Mann ist dieselbe Figur aus
`blender_villager` in einer Sitzhaltung: Oberschenkel nach vorn über das Fass,
Unterschenkel an der Flanke herunter, Fuß im Steigbügel, Hüfte auf der
Sattelhöhe, die der Pferdebauer zurückmeldet. Beide getrennt auf dem Canvas zu
posieren war genau das, was die alte Kavallerie wie einen über einem Pony
schwebenden Mann aussehen ließ. Der Späher reitet leicht mit Speer, der Ritter
im Kettenhemd mit Schild, der Kavallerist in der Brigantine mit dem
Anderthalbhänder; im Angriff wird das Pferd pariert und steigt.

### Belagerungsgerät und Schiffe

`tools/blender_machines.py`. Diese sind die einzigen Dinge im Spiel, die größer
sind als die Kachel, auf der sie stehen — und dafür ist nichts zu tun: das
Sheet misst seine Zelle aus der Geometrie und merkt sich, wo der Ursprung darin
liegt. Ein Trebuchet, das drei Kacheln hoch ist, und eine Fregatte, die zwei
Kacheln lang ist, hängen über ihre Kachel hinaus wie das Dach eines Gebäudes.
Was sich ändert: die Einzelbilder *einer* Maschine unterscheiden sich stark im
Umfang — der Wurfarm eines Trebuchets überstreicht einen Viertelkreis —, also
wird die Zelle über alle Bilder und beide Richtungen zugleich gemessen, sonst
wäre der Arm mitten im Wurf abgeschnitten.

- **Rammbock** — ein hautgedecktes Schutzdach auf vier Rädern, der Balken hängt
  an Seilen darin. Die Mannschaft schwingt den Balken, nicht das Dach; beim
  Treffer ruckt der ganze Wagen.
- **Mangonel** — Torsionsgeschütz: der Arm steckt in einem Seilbündel zwischen
  zwei Ständern und schnellt gegen einen gepolsterten Querbalken.
- **Trebuchet** — Gegengewichtsgeschütz: der Kasten fällt, der lange Arm
  peitscht herum, die Schleuder gibt oben frei.
- **Schiffe** — Rumpf entlang des Kiels geloftet. Der **Sprung** (das Ansteigen
  des Schandecks zu Bug und Heck) steckt in den Ringhöhen, nicht in der
  Bemalung — das ist es, was ein Boot wie ein Boot aussehen lässt statt wie
  einen schwimmenden Stamm. Dazu Steven, Ruderblatt, Berghölzer, Mast mit Rah
  und Segel samt Spielerfarbe im Segeltuch, Wanten und Vorstag. Die Galeeren
  haben je eine Ruderbank pro Seite, die durchzieht; Kogge und Kriegsschiffe
  Kastelle vorn und achtern; die Fregatte eine Breitseite, die beim Feuern
  zurückläuft. Ein Kielwasser setzt sie ins Wasser statt daraufzustellen.

Die Maßstäbe sind Spielmeter, keine echten: ein Trebuchet ist in Wirklichkeit
zwölf Meter und eine Fregatte vierzig — bei dem Maßstab, der einen Mann auf
24 px bringt, wären das bildschirmfüllende Kolosse.

### Bäume, Vorkommen und der Boden

`tools/blender_props.py` und `tools/blender_ground.py`, zusammen
`npm run render:world`.

**Requisiten** bewegen sich nie, also enthalten ihre Sheets keine Animation:
die Spalten sind **Varianten**. Ein Wald aus einem hundertmal gestempelten Baum
ist das deutlichste Anzeichen dafür, dass eine Karte generiert wurde — also
bekommt jede Art vier bis fünf Bauten, die sich in Höhe, Neigung und Krone
unterscheiden, und die zweite Zeile liefert die gespiegelten Fassungen
kostenlos: acht Erscheinungen aus einem Render. Die Variante kommt aus der
Knoten-ID, nicht aus der Uhr, sonst wechselte ein Baum jedes Bild die Gestalt.

Nadelbäume mit gestaffelten Zweigkränzen und Wurzelanläufen, Laubbäume mit
Astgabeln und Kronenballen, Beerensträucher mit einzelnen Früchten. Erz kommt
als Haufen (Ton, Sand: rutschende Kegel mit Klumpen im Hang) oder als
Blockcluster (Stein, Kohle, Eisen, Kupfer, Gold: kantige Brocken mit sichtbaren
Adern und Abschlag am Fuß).

**Der Boden** bleibt ein Path2D-Fill pro Geländeart — ein Sprite je Kachel
wären zehntausend `drawImage`-Aufrufe pro Bild. Nur ist die Füllung jetzt ein
`CanvasPattern` statt einer Farbe. Damit das funktioniert, muss das Bild **im
Bildschirmraum** nahtlos kacheln: das Gitter der Kachelmittelpunkte hat die
Perioden (64, 0) und (0, 32) px, ein Bild von 128×64 wiederholt sich also
korrekt, wenn sein Inhalt über je zwei Kacheln periodisch ist. Alles, was auf
dem Boden liegt, hängt deshalb an `((x+y) & 1, (x−y) & 1)` — vier
Ausschmückungen, die sich exakt wiederholen, und ein Grasbüschel, das der
rechte Rand abschneidet, wird vom Zwilling am linken Rand vervollständigt.

Eine Falle dabei: die prozeduralen Oberflächen werden über **Objektkoordinaten**
getrieben. Kacheln, die an ihrer Weltposition gebaut werden, lassen die
Maserung über die Karte wandern und reißen an der Wiederholungsnaht auf. Sie
werden deshalb im Ursprung gebaut und danach verschoben.

Verankert ist das Muster auf Iso (0,0) — genau dort, wo die Kameratransformation
des Spiels es hinlegt —, also bleibt die Textur beim Scrollen mit dem Gitter
verschweißt.

### Verdeckte Einheiten

Wer hinter einem Haus steht, verschwindet sonst. Statt einer ausgefüllten
Farbfigur bekommt er einen **Umriss seiner eigenen Silhouette**: das Sprite um
zwei Pixel gespreizt, die Figur selbst wieder herausgestanzt, einmal pro Sheet
und Spielerfarbe gebaut. Gezeichnet wird nur innerhalb der Gebäude, die
tatsächlich vor ihm liegen — die Beine, die unter der Traufe hervorschauen,
behalten ihr normales Bild.

Die Clip-Fläche ist nicht die Kachelraute: ein Gebäude füllt seine Kacheln
nicht aus, und die volle Raute mal Firsthöhe umrandet jeden, der daneben im
Freien steht. Sie kommt aus den Zahlen der Modelle selbst — Wände auf 78 % der
Grundfläche, Dachüberstand 10 %, Traufe auf Kataloghöhe mal 1,40, First aus dem
`apex` des Sprites. Ein flacher Deckel in Firsthöhe wäre falsch: das Dach ist
geneigt, die Traufe an den Seitenecken liegt deutlich tiefer.

### Man sieht, wofür ein Gebäude da ist

Jedes Gebäude besteht aus einer von 15 Grundformen plus aufgesetzten Merkmalen,
die seine Funktion zeigen — 95 Gebäude, 95 verschiedene Erscheinungsbilder:

| | |
| --- | --- |
| Ziegelbrennerei | Hof mit Kuppelofen, glühendem Schlund, Schornstein und Ziegelstapeln |
| Mühle | runder Turm mit Flügeln, die sich drehen — solange sie mahlt |
| Bergwerk | Hang mit Stollenmund, Förderturm mit laufendem Seilrad, Erzkarren |
| Bäckerei | Ofenmaul mit Glut, rauchender Schornstein, Brotgestell |
| Weberei | Webstuhl im Inneren, Tuchbahnen auf der Leine im Wind |
| Kirche | heller Stein, Kirchturm mit Spitze und Kreuz |
| Burg | Bergfried mit Zinnen, Ecktürmen, Schießscharten und Banner |
| Getreidehof | gepflügtes Feld mit Halmen, die sich im Wind wiegen |
| Hafen | Bohlensteg auf Pfählen, Kran, Anker, Kisten |
| Leuchtturm | schlanker Turm mit pulsierendem Licht und Lichtkegel |

Mehrere Merkmale lesen den Betriebszustand: **steht die Produktion, geht das
Feuer aus.** Der Ofen wird dunkel, die Mühlenflügel halten an, der Rauch hört
auf, der Hammer hört auf zu schlagen — und ein roter Punkt am Dach sagt, dass
etwas fehlt.

### Der Dorfplatz

Jedes fertige Stadtzentrum bekommt einen **Platz**: ein Lagerfeuer mit Kessel
am Dreibein, drei Sitzbaumstämme und ein Holzstapel, alle drei in Blender
modelliert (`build_campfire` und Nachbarn in `tools/blender_props.py`). Das
Feuersheet ist das einzige Requisiten-Sheet, dessen Spalten keine Varianten
sind, sondern **sechs Bilder einer Schleife** — der Renderer läuft sie mit neun
Bildern pro Sekunde ab, damit die Flammen flackern.

Wer nichts zu tun hat, geht dorthin. Vorher schlenderten unbeschäftigte
Einwohner zwischen zufälligen Gebäuden umher, was eine Siedlung eher wie einen
Ameisenhaufen aussehen ließ; jetzt setzen sie sich ans Feuer, schauen hinein
und bleiben sitzen. Der Sitzplatz kommt aus der Einheiten-ID, also behält jeder
seinen Platz, statt bei jeder Gelegenheit einen neuen zu suchen.

Wo der Platz liegt, ist eine reine Funktion des Weltzustands (`villageSquare`
in `src/entities_building.js`) — nichts davon steht im Spielstand, jeder Client
rechnet dasselbe aus, und ein alter Spielstand bekommt seinen Platz geschenkt.
Gesucht wird die Seite des Stadtzentrums mit dem wenigsten Bewuchs; mitten im
Wald gibt es zunächst keinen Platz, bis die Bäume fallen. **Bebauen lässt sich
der Platz nicht** — `canPlace` schließt ihn aus, das Bauvorschau-Gespenst wird
dort von selbst rot.

### Wie die Wirtschaft funktioniert

Ein bewusster Hybrid aus beiden Vorbildern:

- **Dorfbewohner** sammeln wie in AoE von Hand: Holz, Stein, Ton, Fleisch, Kräuter.
- **Abbaubetriebe** (Minen, Steinbrüche, Höfe) arbeiten ein Vorkommen im Umkreis
  selbstständig ab — sie brauchen aber Personal.
- **Alles ab Stufe 1** entsteht in Betrieben, die Waren aus dem Lager verbrauchen
  und neue erzeugen: Ton + Kohle → Ziegel, Getreide → Mehl → Brot, Flachs +
  Holz → Papier + Leder → Bücher.

Ein Betrieb läuft nur, wenn **vier** Dinge stimmen. Fehlt eines, sagt die
Oberfläche welches:

| Zustand | Bedeutung |
| --- | --- |
| `nicht an ein Lager angebunden` | außerhalb der Reichweite jedes Lagergebäudes |
| `keine Arbeiter verfügbar` | zu wenig freie Einwohner — mehr Wohnhäuser bauen |
| `Vorkommen erschöpft` | das Vorkommen im Umkreis ist leer |
| `Waren fehlen` | ein Eingangsstoff ist alle |

**Betriebe werden von Hand besetzt.** Ein fertiges Gebäude stellt automatisch
ein, was frei ist — danach entscheidest du. Im Auswahlfenster steht die
Belegschaft als Kästchenreihe (▣▢▢), zwei Knöpfe weisen zu und ziehen ab, und
über jedem Gebäude auf der Karte zeigen dieselben Kästchen, wer wo arbeitet.
**Ein halb besetzter Betrieb arbeitet halb so schnell**, statt ganz zu stehen —
Leute umzuverteilen ist eine Entscheidung, keine Katastrophe.

**Es gibt genau eine Bevölkerung.** Dieselben Menschen, die in deinen Häusern
wohnen, bemannen die Werkstätten und füllen die Reihen des Heeres — wer in der
Bäckerei steht, kann nicht zugleich Soldat sein. Die Anzeige nennt eine einzige
Zahl: *vergeben von verfügbar*. Mehr Wohnhäuser heben die Grenze. Sind die
Bedürfnisse nicht gedeckt, sinkt die Zufriedenheit, Häuser leeren sich, und
Steuern wie Arbeitskräfte brechen zugleich weg.

**Menschen essen, was da ist.** Jede Schicht hat einen Nahrungsbedarf, den Brot,
Fisch *oder* Fleisch decken — was gerade im Lager liegt. Ohne diese
Austauschbarkeit verhungert eine Stadt neben einer vollen Speisekammer, und
dann fehlt die Bevölkerung, um die Bäckerei zu besetzen, die das Brot backen
würde. Unterversorgung bremst das Wachstum und lässt die Häuser schrumpfen,
leert sie aber nie ganz.

**Sammelpunkte sind Arbeitsaufträge.** Ein Rechtsklick mit ausgewähltem
Stadtzentrum auf einen Wald schickt jeden neuen Dorfbewohner sofort zum Holzen;
auf eine Baustelle gesetzt, tritt er der Bautruppe bei. Neue Bevölkerung ist so
in dem Moment nützlich, in dem sie erscheint.

**Jede Ware hat ein gezeichnetes Symbol** — ein Scheit mit Jahresringen, ein
Bretterstapel, ein Barren, ein Brotlaib. Das waren zwischenzeitlich Emoji, was
ein Fehler war: auf einem System ohne farbige Emoji-Schrift wird daraus für
jede Ware dasselbe graue Kästchen. Die Symbole sind jetzt SVG-Formen, die aus
einer gemeinsamen Bibliothek zusammengesetzt werden.

**Angezeigt wird, was jetzt zählt.** Rohstoffleiste, Lager, Baumenü und
Baum-Browser blenden alles aus, was in der aktuellen Epoche noch unerreichbar
ist — 43 Waren und 98 Gebäude auf einmal wären Rauschen, keine Information. Ein
Schalter im Lager und im Baum zeigt bei Bedarf den vollen Umfang.

## Steuerung

| Eingabe | Wirkung |
| --- | --- |
| Linksklick / Ziehen | Auswählen, Rahmenauswahl |
| Doppelklick | Alle Einheiten dieses Typs auf dem Bildschirm |
| Rechtsklick | Kontextbefehl (gehen, sammeln, bauen, angreifen, einquartieren) |
| `Shift` | Auswahl erweitern |
| `B` / `V` | Baumenü Wirtschaft / Militär |
| `A` + Klick | Angriffsbefehl auf eine Position |
| `H` Stadtzentrum · `.` untätiger Dorfbewohner · `S` anhalten |
| `Strg`+`1`–`9` Gruppe speichern, `1`–`9` abrufen (2× = hinspringen) |
| Pfeiltasten / Bildschirmrand Kamera · Mausrad zoomen · Leertaste zur Auswahl |
| `P` Pause (nur offline) · `Shift`+`F` Karte aufdecken |
| `Esc` Menü (Pause, Tempo, Spielstände, Aufgeben) · `F2` Statistiken |
| `Strg`+`S` schnellspeichern · `Strg`+`L` Schnellspeicher laden |

## Statistiken

Der Mitschnitt (`src/stats_history.js`) schreibt alle fünf Simulationssekunden
für jeden Spieler acht Werte fort: Punktzahl, Militär, Dorfbewohner,
Bevölkerung, Gebäude, gesammelte Rohstoffe, getötete und verlorene Einheiten.
Er läuft auf Simulationszeit, nicht auf Wanduhrzeit — Tempo 3x, Pause und ein
verstecktes Browser-Tab zeichnen dieselbe Kurve, und in einer Online-Partie
zeichnet jeder Client dieselbe. Ab 720 Punkten wird jeder zweite verworfen und
der Abstand verdoppelt, damit eine lange Partie nicht unbegrenzt wächst.

`F2` (oder der Knopf **Statistik**) zeigt das Ganze jederzeit als
Liniendiagramm mit einer Reiterzeile je Kennzahl; der Mauszeiger im Diagramm
liest die Werte aller Spieler zu diesem Zeitpunkt ab. Darunter stehen die
Summen, die keine Kurve brauchen. Derselbe Aufbau bildet den Endbildschirm bei
Sieg, Niederlage und Aufgabe. Der Mitschnitt liegt im Spielstand, ein
geladenes Spiel bringt seine Vorgeschichte also mit.

## Speichern und Laden

Ein Spielstand enthält die Karte **nicht**. Gelände, Wälder, Vorkommen und
Startplätze fallen aus dem Seed, und `generateMap` ist bitgenau deterministisch,
weil Lockstep das ohnehin verlangt. Gespeichert wird also der Seed plus alles,
was seither auf der Karte passiert ist:

- Einheiten und Gebäude als reine Daten. `def` ist eine Referenz in die
  Inhaltstabellen und wird beim Laden aus `type` neu angehängt; Verweise
  zwischen Entitäten (Besatzung, letzter Angreifer, Geschossziele) stehen als
  Id in der Datei.
- **Das RNG-Wort.** Der Seed allein würde den Strom von vorne starten, nicht ab
  dem gespeicherten Tick — `U.makeRng` legt seinen Zustand deshalb offen.
- Nur die Rohstoffvorkommen, die sich vom Generator unterscheiden: abgebaut,
  gefällt oder weggelaufen. Das sind ein paar Hundert statt mehrerer Tausend.
- Der erkundete Nebel als Lauflängen, Straßen als Kachelliste.

`startGame()` ist dafür in `setupMatch()` (leerer Zustand + Karte) und den
Startaufbau geteilt: Laden heißt „dieselbe Karte erzeugen und die Partie wieder
darauflegen". Ergebnis sind **30–50 KB JSON** für eine ausgewachsene Partie.

Vier Plätze liegen im `localStorage`, dazu Export und Import als Datei. **Online
kann nicht gespeichert werden** — der Zustand liegt dort auf allen Clients
gleichzeitig, einen davon zurückzusetzen wäre ein Desync.

Geprüft wird das nicht am Zustand direkt nach dem Laden — das zeigt nur, dass
die Hash-Eingaben überlebt haben. `test/savegame.js` gabelt die Partie: Original
und geladener Stand spielen dieselbe Spanne weiter und werden Turn für Turn
verglichen. Ein vergessenes Feld treibt die beiden Zeitlinien auseinander, und
der Test nennt den ersten abweichenden Turn. Gegengeprüft mit einem absichtlich
weggelassenen RNG-Zustand: erkannt elf Ticks nach der Gabelung.

## Multiplayer: wie es funktioniert

Das Spiel nutzt **Lockstep** — dasselbe Modell wie das Original. Jeder Client
rechnet die vollständige Simulation; über die Leitung gehen ausschließlich
Befehle, nie Spielzustand.

```
Spieler klickt  →  Command  →  Server  →  Turn-Paket an alle  →  jeder Client
                                                                  führt es beim
                                                                  selben Tick aus
```

- **Tick** 50 ms (20 Hz), **Turn** 3 Ticks (150 ms). Der Server sammelt die
  Befehle eines Turns und verschickt sie als ein Paket; ein Client simuliert die
  Ticks eines Turns erst, wenn dessen Paket da ist.
- **Bandbreite** ist vernachlässigbar — ein Befehl sind ein paar Dutzend Byte,
  ein Spieler erzeugt selten mehr als zwei pro Sekunde.
- **Der Server kennt die Spielregeln nicht.** Er vergibt einen Seed, hält die
  Turn-Uhr und leitet weiter. Weil er die einzige Stelle ist, an der Befehle
  geordnet werden, sehen alle Clients dieselben Befehle in derselben Reihenfolge.
- **Besitz wird serverseitig gestempelt.** Ein Client kann ausschließlich seinen
  eigenen Slot befehligen, egal was er sendet.
- **Desync-Erkennung**: alle 20 Turns schickt jeder Client einen Zustands-Hash.
  Weichen sie ab, meldet der Server es allen Beteiligten.

Der Einzelspielermodus läuft über dieselbe Befehlsschicht mit einem lokalen
Treiber — der Netzcode-Pfad wird also in jeder Partie mitgetestet, nicht nur online.

### Determinismus

Lockstep verlangt bitgenau identische Simulationen. IEEE-754 garantiert das für
`+ - * /` und `sqrt`, **nicht** aber für `Math.hypot`, `pow`, `sin`, `cos` oder
`atan2` — die sind implementierungsabhängig und driften zwischen Engines. Deshalb
gilt in `src/utils.js`, `world.js`, `entities_*.js`, `ai.js`, `commands.js` und im
`simTick` von `game.js`:

- kein `Math.random()` — jede Zufallsentscheidung zieht aus `G.rng`, dem aus dem
  Seed abgeleiteten Strom
- keine der oben genannten Funktionen; `U.dist` nutzt `sqrt`, Richtungen kommen
  aus `U.randomDir` (Rejection Sampling ohne Trigonometrie), der Backoff aus
  einer Konstantentabelle
- fester Zeitschritt; „schneller spielen" heißt *mehr Ticks*, nie ein größeres `dt`
- das A\*-Knotenbudget gilt pro **Tick**, nicht pro Frame — sonst würde ein Client
  mit 30 fps andere Wege planen als einer mit 144 fps

`Math.atan2` steht noch im Code, aber ausschließlich für `unit.facing`, das nur
der Renderer liest.

## Tests

```bash
npm test                  # alle sechs, ~80 s
npm run test:content      # nur die Baumprüfung, sofort
npm run test:determinism  # nur der Determinismus-Test, länger
npm run test:net          # nur der Netzwerk-Test
npm run test:save         # nur der Speicherstand-Test
npm run sim               # Balance-/Performance-Probe (KI gegen KI)
```

| Test | Was er prüft |
| --- | --- |
| `test/determinism.js` | Zwei völlig getrennte Simulationen derselben Partie, identischer Befehlsstrom, Hash-Vergleich nach **jedem** Turn. Meldet den *ersten* abweichenden Turn — dort sitzt der Fehler. |
| `test/netmatch.js` | Startet den echten Server, verbindet zwei echte WebSocket-Clients, spielt eine Partie über das echte Protokoll. Prüft Lobby, Slot-Vergabe, Seed-Verteilung, Bau-Kette, Besitz-Stempel und Desync-Melder. |
| `test/savegame.js` | Speichert eine laufende Partie, lädt sie in einen frischen Kontext und lässt beide Zeitlinien dieselbe Spanne weiterlaufen. Verglichen wird jeder Turn — ein Feld, das der Spielstand vergisst, zeigt sich als Abweichung. |
| `test/browser.js` | Führt das gebaute `public/index.html` gegen ein minimales DOM aus: `boot()`, Menü, Spielstart, Schleife, Renderer, Befehlsschicht. Fängt genau die Fehler, die sonst nur als weiße Seite auffallen. |
| `test/looks.js` | Prüft, dass jedes Gebäude ein eigenes Erscheinungsbild hat: Eintrag vorhanden, Merkmale definiert, und keine zwei Gebäude mit identischer Beschreibung. Ein neu eingetragenes Gebäude ohne Aussehen wäre sonst still ein brauner Kasten. |
| `test/content.js` | Prüft den Baum auf Widersprüche: unerreichbare Voraussetzungen, Waren, die niemand herstellt, Kosten in Gütern, die es noch nicht gibt — und Zeitalter, die Gebäude verlangen, die sie selbst erst freischalten. Genau dieser Deadlock steckte im ersten Entwurf. |
| `test/headless.js` | Kein Pass/Fail — Balance und Performance: Wirtschaft, Zeitalter, Armeegrößen, Verluste, ms/Tick, A\*-Kosten. |

Der Determinismus-Test wurde gegen eine absichtlich eingebaute Abweichung
geprüft: ein einziger zusätzlicher RNG-Zug bei Tick 200 wird bei Turn 90
(Tick 270) erkannt und schlägt fehl. Ein Test, der nicht scheitern kann, prüft
nichts.

## Performance

Gemessen über eine Partie mit zwei „schweren" KIs (`npm run sim`), aufgeschlüsselt:

| Bereich | Anteil der Simulationszeit |
| --- | --- |
| A\*-Wegfindung | ~86 % |
| Einheitenlogik (ohne Pathing) | ~10 % |
| KI, Gebäude, räumlicher Hash | ~4 % |

Bei 20 Hz kostet die Simulation im Mittel unter 1 % eines Kerns; das Rendering
ist teurer. Die Wegfindung hängt an drei Reglern, die zusammen einen früheren
Frame-Killer entschärft haben (25 Simulationsminuten fielen von ~200 s auf ~10 s):

1. jede Neuplanung läuft über eine Abklingzeit mit exponentiellem Backoff bei
   Fehlschlägen — vorher planten unerreichbare Ziele *jeden Frame* neu
2. lange Wege bekommen ein Knotenlimit; A\* liefert einen Teilweg, der Rest wird
   bei Ankunft neu geplant
3. ein globales Knotenbudget pro Tick deckelt den schlimmsten Fall

## Aufbau

| Datei | Inhalt |
| --- | --- |
| `src/utils.js` | Mathe, seedbarer RNG, A\* mit Knotenbudget, Isometrie, Determinismus-Helfer |
| `src/data.js` | Zeitalter, Einheiten, Gebäude, Technologien, Rohstoffvorkommen |
| `src/world.js` | Kartengrid, Kartengenerator, Belegung, Nebel des Krieges |
| `src/entities_*.js` | Bewegung, Sammeln, Bau, Kampf, Warteschlangen — nach Zuständigkeit aufgeteilt: `entities_core` (Geometrie, Spatial-Hash), `entities_player` (Ressourcen, Bevölkerung), `entities_stats` (Kampfwerte, Schaden), `entities_spawn`, `entities_movement`, `entities_gather`, `entities_build`, `entities_combat`, `entities_unit`, `entities_building`, `entities_research` |
| `src/commands.js` | Befehlstypen und ihre Ausführung — der einzige Weg, Zustand zu ändern |
| `src/net.js` | Lockstep-Client: Turn-Gating, Befehlsversand, Zustands-Hash |
| `src/ai.js` | KI-Gegner |
| `src/render_*.js` | Isometrischer Renderer, Minimap — nach Zuständigkeit aufgeteilt: `render_core` (Kamera/Projektion), `render_ground`, `render_wildlife`, `render_sprites` (Atlanten/Zell-Lookup), `render_build` (Gebäude-Look-Tabelle), `render_props_*` (Requisiten je Bereich: generic/culture/industry/extraction/farm/harbor/military), `render_square` (Dorfplatz: Feuer, Bänke, Holzstapel), `render_scene_buildings`, `render_units`, `render_occlusion`, `render_fx`, `render_scene` (Haupt-Loop), `render_minimap` |
| `src/input.js` | Maus, Tastatur, Auswahl — erzeugt Befehle, ändert nie Zustand |
| `src/stats_history.js` | Der Mitschnitt der Partie: Punktzahl, Militär, Dorfbewohner, Gebäude und Rohstoffe alle paar Simulationssekunden je Spieler |
| `src/ui_*.js` | Rohstoffleiste, Auswahlpanel, Befehlskarte — nach Zuständigkeit aufgeteilt: `ui_core` (Zustand, Tooltips, Toasts), `ui_topbar`, `ui_scoreboard`, `ui_selection`, `ui_commands` (Befehlskarte + Warteschlange), `ui_panels` (Lager + Baum), `ui_stats` (Diagramm + Endbildschirm), `ui_gamemenu` (Menü-Popup) |
| `src/save.js` | Spielstände: serialisieren, laden, `localStorage`, Datei-Export |
| `src/menu.js` | Startbildschirm, Online-Lobby, Netzwerkanzeige |
| `src/game.js` | Spielzustand, Partie-Setup, feste Zeitschleife, Siegbedingung |
| `server/server.js` | Statische Auslieferung, Räume, Turn-Uhr, Befehlsrelay, Desync-Melder |
| `test/_simharness.js` | Die Client-Simulation ohne Renderer und Transport, von mehreren Tests geteilt |

Beim Entwickeln lädt `index.html` die Module einzeln; `node build.js` fügt sie zu
`public/index.html` zusammen, der einzigen Datei, die der Server ausliefert.

## Betrieb

```bash
PORT=9000 npm start      # anderer Port
```

Der Server braucht nichts außer Node ≥ 18 und `ws`. Hinter einem Reverse Proxy
muss der WebSocket-Upgrade auf dieselbe Adresse durchgereicht werden — der Client
verbindet sich auf `location.host`, unter HTTPS automatisch per `wss://`.

### Docker

```bash
docker compose up --build        # baut und startet auf http://localhost:8130
PORT=9000 docker compose up      # anderer Port auf dem Host
```

Das `Dockerfile` ist zweistufig: die erste Stufe lässt `build.js` laufen, die
zweite bekommt nur `public/`, `server/` und `node_modules` — Blender und die
Render-Skripte sind reine Entwicklungswerkzeuge und bleiben draußen.

Gebaut wird aus dem Arbeitsverzeichnis, nicht aus einem frischen Checkout:
`assets/buildings/` und `build/webp/` stehen in `.gitignore`, müssen also lokal
schon da sein. Ist `build/webp/` leer oder fehlt es, gehen die PNGs raus statt
der WebP-Zwillinge — ein `mkdir build/webp` reicht dann, damit der Build durchläuft.

### Was noch offen ist

- **Wiederverbinden** nach Verbindungsabbruch gibt es nicht: wer rausfliegt,
  gilt als aufgegeben. Den Zustands-Schnappschuss, den Lockstep dafür bräuchte,
  gibt es mit `src/save.js` inzwischen — was fehlt, ist der Weg drumherum: ihn
  über den Server zu verschicken und den Wiedereinsteiger an der richtigen
  Turn-Nummer einzuhängen.
- **Nebel des Krieges ist clientseitig.** In Lockstep kennt jeder Client den
  ganzen Zustand — ein manipulierter Client könnte die Karte aufdecken. Gegen
  Freunde ist das egal; gegen Fremde bräuchte es einen autoritativen Server.
- **Kein Zuschauermodus und kein Aufzeichnen.** Beides wäre mit dem Befehlsstrom
  leicht nachzurüsten: er ist bereits die vollständige Beschreibung einer Partie.
