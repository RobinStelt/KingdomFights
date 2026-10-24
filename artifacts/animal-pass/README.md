# Tiergrafik-Pass, 18. September 2026

Vier Arten in `tools/blender_beasts.py` überarbeitet: Schaf, Wildschwein,
Rothirsch und Feldhase. `before/` enthält den tatsächlichen Arbeitsstand vor
diesem Pass, einschließlich Quellcode, Atlanten und Manifest. Andere bereits
vorhandene Projektänderungen wurden nicht zurückgesetzt.

## Ergebnisse

- Abgerundete Rumpf- und Kopfgeometrie, kleinere eingelassene Augen.
- Zusammenhängendes Wollvlies mit unregelmäßiger Kontur statt glatter Außenkante.
- Modellierte Borsten am Wildschwein und gebogene Hauer.
- Rotbrauner Hirsch, Halsmähne, breitere Ohren und gebogene Geweihstangen.
- Schlankere Hasenohren mit schwarzen Spitzen, helle Schnauze, veränderte Proportionen.
- Kopfteile folgen der Kopfhaltung. Liegende Posen aktualisieren ihre Transformation
  vor der Atlasvermessung, damit Geweihe nicht abgeschnitten werden.
- Tieratlanten mit dreifacher Auflösung; Spielgröße und Zeiten bleiben gleich.
  Die bestehenden Kavallerieatlanten wurden nicht verändert.

## Vergleiche und Prüfung

`studies-comparison.png`: Blender-Detailbilder mit identischer Kamera und Beleuchtung.
`comparison.png`: echte Sprites, fünffach und in Originalgröße.
`grazing-comparison.gif`: synchroner Vorher-/Nachher-Vergleich.
`all-directions.png`: alle acht Richtungen. `game-zoom-*.png`: Sichtprüfung im
echten Spielclient; die Tiere stehen dafür in einer pausierten Testszene.

Die Vergleichsseite liegt unter `tools/animal_preview.html` und benötigt einen
HTTP-Server im Repository-Stamm. Sie zeigt alle Bewegungen und Blickrichtungen.
Die `.blend`-Dateien in `before/` und `after/` sind editierbare Detailstudien.

Prüfungen: `npm test`; `tools/animal_validate.py` prüft alle 736 Frames auf passende
Atlasmaße, leere Bilder und abgeschnittene Zellränder. Die Browserprüfungen laufen
mit Playwright/Edge. Prüfprotokolle liegen in diesem Verzeichnis.

## Referenzen

- [British Deer Society: Red deer](https://bds.org.uk/information-advice/about-deer/deer-species/red-deer/): Körperfarbe, Spiegel, Geweih.
- [Mammal Society: Wild boar](https://mammal.org.uk/british-mammals/wild-boar): Borstenmähne, Kopf, Hauer.
- [Mammal Society: Brown hare](https://mammal.org.uk/british-mammals/brown-hare): schwarze Ohrspitzen, Hinterläufe, Augen.
- [National Sheep Association: Rassenfotos](https://nationalsheep.org.uk/for-the-public/culture/sheep-breeds/): dichtes Vlies, dunkles Gesicht und Beine.

Die Quellen dienen als Modellierungsreferenz; ihre Fotos sind nicht Bestandteil der Spielassets.

## Nachbesserung, 19. September

Das Wildschwein hat jetzt eine durchgehende, hochaufgelöste Oberfläche von der
Schulter über den niedrigen, kräftigen Nacken bis zur Schnauze. Ohrmuscheln,
Nasenlöcher, Maulspalte, Nackenborsten und gespaltene Hufe sind ausmodelliert.
`boar-neck-comparison.png` zeigt Ausgangsstand, ersten Pass und Nachbesserung;
`round1/` sichert den ersten Pass.

Die Vergleichsseite lädt Manifest und Atlas ohne veralteten Browsercache und
übernimmt nur vollständig geladene Bilder mit passenden Abmessungen. Während
eines Renderexports bleibt das vorherige vollständige Bildpaar animiert. Neue
Exporte werden automatisch erkannt. Bildzähler, Pause/Weiter und ein manueller
Ladeknopf machen den Wiedergabestatus sichtbar. Die großen unteren Bilder sind
ausdrücklich als statische Detailstudien bezeichnet.

Die Browserprüfung vergleicht nun tatsächlich geänderte Canvas-Bildpunkte und
prüft zusätzlich Pause/Weiter bei jeder bewegten Animation.
