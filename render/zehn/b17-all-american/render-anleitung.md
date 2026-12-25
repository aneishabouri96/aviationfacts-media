# Render-Anleitung B-17 "All American III", 3D-Einstellungen A, B, C (MacBook Pro, Blender 5.x, EEVEE)

Ordner `youtube/short-b17-all-american/3d/`: `scenes.py`, `model/` (2 GLB), `tex/` (6 PNG, ohne Hakenkreuz). Alles liegt bei. Nur wenn ein Modell fehlt, lädt das Skript es von Hugging Face.
Wenn `blender` nicht im PATH ist: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`

| Einstellung | Schnitt-Szene | Satz | Bilder | davon im Schnitt |
|---|---|---|---|---|
| A | 04 | Then a German fighter crashed into it. | 98 | 83 |
| B | 05 | Its wing sliced into the bomber's body. | 99 | 84 |
| C | 14a, 14b, 15a | The left side was cut open ... metal beams and some skin | 206 | 191 |

## 1. Bewegungsprobe (Pflicht vor dem Endlauf: EEVEE, 540x960, 12 Bilder)
```
cd youtube/short-b17-all-american/3d
blender -b -P scenes.py -- A frames12 0.8    # Jäger kommt von vorn rechts über den Bug
blender -b -P scenes.py -- B frames12 0.2    # Flügel trifft den hinteren Rumpf, Schnitt läuft von rechts oben nach links unten
blender -b -P scenes.py -- C frames12 0.45   # Kamera schwenkt hinter dem Heck nach rechts, Gelb blendet ein
```
Ergebnis: `render/probeA_kontakt.png`, `probeB_kontakt.png`, `probeC_kontakt.png` (4x3, von links nach rechts, oben nach unten), Einzelbilder in `render/probeA/` usw.
Prüfen: Propeller = blasse Scheiben, Boden flackert nicht, der Riss ist ein echtes Loch (keine schwarze oder graue Fläche), Jäger fliegt mit der Nase voran nach hinten, Trümmer fliegen nach hinten weg, Gelb blendet weich ein.

## 2. Endlauf (1080x1920, 30 B/s, 64 Samples)
```
blender -b -P scenes.py -- A eevee    # -> render/sA/f_0001.png ... f_0098.png
blender -b -P scenes.py -- B eevee    # -> render/sB/f_0001.png ... f_0099.png
blender -b -P scenes.py -- C eevee    # -> render/sC/f_0001.png ... f_0206.png
```
Ein abgebrochener Lauf setzt fort (vorhandene Bilder bleiben). Für einen neuen Lauf vorher `render/sA` usw. löschen. A und B haben Bewegungsunschärfe und brauchen daher länger je Bild als C.

## 3. MP4 (optional, die PNG-Folgen reichen für den Schnitt)
```
for x in A B C; do ffmpeg -y -framerate 30 -i render/s$x/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 14 render/s$x.mp4; done
```

## Sonstiges
- Einzelbild EEVEE: `blender -b -P scenes.py -- C preview 0.7` -> `render/previewC.png` (Zahl = Stelle 0 bis 1)
- Zurück in den Schnitt: `SHORT=/tmp/bau/b17-all-american bash src/3d2clip.sh <Pfad zu render/>`, danach `src/final.sh`
- **EEVEE wurde im Container nicht getestet** (dort nur Cycles-Standbilder). Deshalb ist die Bewegungsprobe Pflicht.
- Nachweis: "B17" und "Bf109" von manilov.ap (Sketchfab), CC BY 4.0, verändert
- Schriftzug "Reconstruction" kommt erst im Endschnitt (subs.py), nicht aus Blender.
