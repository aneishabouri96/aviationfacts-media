# Render-Anleitung Skyhook, 3D-Einstellungen 10, 11, 12, 13, 19 (Abheben) und 15 (Einziehen) (MacBook Pro, Blender 5.x)
Ordner `youtube/short-skyhook/3d/`. Nötig sind nur: `scenes.py`, `lib_man.blend`, `lib_p2v.blend`, `ortho/in.jpg`, `ortho/out.jpg`. Kein Netz, keine weiteren Dateien.
Falls `blender` nicht im PATH ist: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`

## 1. Bewegungsprobe (Pflicht, EEVEE, halbe Größe, je 12 Bilder am Stück)
```
cd youtube/short-skyhook/3d
blender -b -P scenes.py -- 10 frames12 0.4
blender -b -P scenes.py -- 11 frames12 0.4
blender -b -P scenes.py -- 12 frames12 0.2    # Lösen vom Boden
blender -b -P scenes.py -- 13 frames12 0.4
blender -b -P scenes.py -- 19 frames12 0.6
blender -b -P scenes.py -- 15 frames12 0.4
```
Ergebnis je Einstellung: `render/probe<nr>/m_####.png` und `render/probe<nr>_kontakt.png` (4x3, links nach rechts, oben nach unten).
Prüfen: 12 Pose geht weich von Sitzen zu Hängen. Seil bleibt am Ring und läuft oben aus dem Bild (nirgends ein Ballon). 11 und 15 Flugzeug fliegt mit der Nase voraus, Propeller sind Scheiben. 13 Fahrspuren und Gras flackern nicht. 15 Mann bleibt am Seil, Abstand zur Luke wird kleiner.

## 2. Endlauf (1080x1920, 30 B/s, EEVEE, 48 Samples)
```
blender -b -P scenes.py -- 10 eevee
blender -b -P scenes.py -- 11 eevee
blender -b -P scenes.py -- 12 eevee
blender -b -P scenes.py -- 13 eevee
blender -b -P scenes.py -- 19 eevee
blender -b -P scenes.py -- 15 eevee
```
| Einstellung | Bilder (davon 6 Reserve) | Ausgabe |
|---|---|---|
| 10 Mann sitzt, Seil nach oben | 65 | render/s10/f_0001.png bis f_0065.png |
| 11 weit, P2V im Anflug | 66 | render/s11/ |
| 12 Abheben | 99 | render/s12/ |
| 13 von oben | 59 | render/s13/ |
| 19 Gurtzeug, Fahrt am Seil hoch | 59 | render/s19/ |
| 15 Einziehen hinter der P2V | 101 | render/s15/ |
| zusammen | 449 | |

Ein abgebrochener Lauf setzt beim nächsten Aufruf fort. Für einen neuen Lauf den Ordner `render/s<nr>` vorher löschen. Dauer auf dem Mac nicht gemessen.
**EEVEE wurde im Container nicht geprüft** (dort läuft nur Cycles, alle Testbilder sind Cycles). Farben und Schatten können leicht abweichen, darum zuerst die Bewegungsprobe ansehen.

## 3. Zurück in den Schnitt
PNG-Ordner nach `/tmp/bau/skyhook/3d/render/s<nr>/` legen, dann (SHORT=/tmp/bau/skyhook, im Ordner prod/):
```
for s in 10 11 12 13 15 19; do python3 render.py $s; done
bash final.sh skyhook.mp4
```
Fehlen PNG, bricht render.py mit "FEHLT" ab; nur Prüfbilder (probe.py) greifen auf die Cycles-Testbilder in 3d/p zurück.
Einzelbild: `blender -b -P scenes.py -- 15 preview .5` ergibt `render/preview15_u050.png`. Container: `python3 scenes.py 15 still .5 34` (Cycles, mehrere Zeitpunkte mit Komma).

## Modelle
- Lockheed P2V Neptune: helijah (Sketchfab 3ddd00be9a31482785c6882f36686171), CC BY 4.0, verändert (Fahrwerk und Staffelzeichen entfernt, Propellerscheiben, Gabel und Luke ergänzt)
- Mann: "Soldier fully rigged character", AnnonymousCreator (Sketchfab d5ee1b51099741d2b5e4010f4f781263), CC BY 4.0, stark verändert (Overall, Gurtzeug, Helm, Brille)
- Schwein in den 2D-Tafeln 6 bis 8: "Piglet", sgrosjean (Sketchfab 8343f141936f4c799ed980a3c7c3ae27), CC BY 4.0
- Luftbild unter Einstellung 15: IGN France, Licence Ouverte
Geladen über Objaverse (huggingface.co/datasets/allenai/objaverse). Neu bauen: build_man.py, build_p2v.py, sprites.py (GLB nach dl/).
