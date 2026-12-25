# Render-Anleitung V-1 mit der Flügelspitze, 11 Einstellungen (MacBook Pro, Blender 5.x)

Ordner: `youtube/short-v1-fluegelspitze/3d/`. Er enthält alles Nötige: `scenes.py` und `model/` (2 GLB, 9 Bilder). Nichts wird nachgeladen.
Wenn `blender` nicht im PATH ist: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`

**Wichtig:** Die Testbilder im Container kamen aus Cycles. EEVEE ist noch nie gelaufen. Deshalb zuerst Schritt 1.

## 1. Bewegungsprobe (Pflicht, EEVEE, halbe Auflösung, 12 Bilder)
```
cd youtube/short-v1-fluegelspitze/3d
for s in 1a 1b 4a 8b 9b 10 11 12 13a 13b 14; do blender -b -P scenes.py -- $s frames12 0.5; done
```
Einzeln: `blender -b -P scenes.py -- 13a frames12 0.5` (letzte Zahl = Stelle in der Fahrt, 0 bis 1).
Ergebnis: `render/probe<id>/m_####.png` und `render/probe<id>_kontakt.png` (4×3, von links nach rechts, von oben nach unten).

Prüfen:
- Boden und Wolken flackern nicht. Boden zieht unter den Flugzeugen nach hinten weg, beide fliegen mit der Nase voran.
- Wolken haben weiche Ränder, keine schwarzen oder eckigen Kästen.
- Propeller ist eine unscharfe Scheibe, Flamme der V-1 ist innen hell und außen durchsichtig.
- 11 und 12: Lücke zwischen Tempest-Flügelspitze und V-1-Flügel bleibt sichtbar. 12: feine helle Linien steigen auf.
- 13a: V-1 rollt von der Tempest weg. 13b: Nase tief, Kurs dreht sich, nie Rückenlage.

## 2. Endlauf, ein Befehl je Einstellung
```
blender -b -P scenes.py -- 1a eevee
blender -b -P scenes.py -- 1b eevee
blender -b -P scenes.py -- 4a eevee
blender -b -P scenes.py -- 8b eevee
blender -b -P scenes.py -- 9b eevee
blender -b -P scenes.py -- 10 eevee
blender -b -P scenes.py -- 11 eevee
blender -b -P scenes.py -- 12 eevee
blender -b -P scenes.py -- 13a eevee
blender -b -P scenes.py -- 13b eevee
blender -b -P scenes.py -- 14 eevee
```
Alle nacheinander: `for s in 1a 1b 4a 8b 9b 10 11 12 13a 13b 14; do blender -b -P scenes.py -- $s eevee; done`

Ergebnis: `render/s<id>/f_0001.png …`, 1080×1920, 30 B/s, je 10 Reservebilder am Ende.

| Einstellung | Bilder | im Schnitt | Inhalt |
|---|---|---|---|
| 1a | 79 | 69 | erstes Bild: V-1 groß von schräg vorn oben, Tempest dahinter |
| 1b | 73 | 63 | von unten gegen den Himmel |
| 4a | 74 | 65 | V-1 allein, ganz im Bild |
| 8b | 54 | 43 | Blick über die Tempest-Kanzel auf die V-1 |
| 9b | 82 | 72 | Tempest holt auf |
| 10 | 85 | 75 | von oben, Tempest zieht daneben |
| 11 | 92 | 82 | Flügelspitze schiebt sich darunter |
| 12 | 76 | 66 | Lücke und Luftstrom nah |
| 13a | 73 | 64 | V-1 rollt weg |
| 13b | 78 | 67 | V-1 trudelt nach unten |
| 14 | 54 | 43 | Tempest dreht allein ab |
| Summe | 820 | 709 | |

Ein abgebrochener Lauf setzt beim nächsten Aufruf fort (vorhandene Bilder bleiben stehen). Für einen neuen Lauf den Ordner `render/s<id>` vorher löschen.

## 3. Zurückgeben
Die Ordner `render/s<id>/` unverändert nach `youtube/short-v1-fluegelspitze/3d/render/` legen, keine MP4 nötig. Der Schnitt liest die PNG-Folgen direkt, Farbe und Schrift kommen erst dort dazu.

## Sonstiges
- Einzelbild EEVEE: `blender -b -P scenes.py -- 1a preview 0` → `render/preview1a.png`
- Testbild im Container: `python3 scenes.py 1a still 0 34` → `p/S1a_u000.png` (Cycles, wenige Samples)
- Nachweis: "Tempest" von manilov.ap (Sketchfab), CC BY 4.0, verändert: https://sketchfab.com/3d-models/tempest-534490e7624d41f791cad16fd6a1a7b8
- Nachweis: "V1 Fieseler Fi 103" von Timothy Maes (Kawaii.panzer, Sketchfab), CC BY 4.0, verändert: https://sketchfab.com/3d-models/v1-fieseler-fi-103-4db3ef636bae45aea89a9ebbdac0dfeb
