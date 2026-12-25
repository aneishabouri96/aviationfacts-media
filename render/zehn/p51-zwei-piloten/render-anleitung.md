# Render-Anleitung P-51, zwei Piloten: 3D-Einstellungen 5b, 11, 12b (MacBook Pro, Blender 5.x)

Ordner: `youtube/short-p51-zwei-piloten/3d/`. Nötig sind: `scenes.py`, `p51.blend`, `lib_mck.blend`, `lib_green.blend`, `poses_mck.json`, `poses_green.json`, `ortho/`, `tex/`. Es wird nichts nachgeladen.
Wenn `blender` nicht im PATH ist: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`
Die .blend-Dateien sind mit 5.3.1 gespeichert. Ein älteres 5.x meldet das beim Öffnen; bricht es ab, Blender aktualisieren.

| Szene | Zu sehen | Bilder | im Schnitt |
|---|---|---|---|
| 5b | P-51 setzt auf dem Feld auf und rollt auf den winkenden Mann zu | 76 (61 + 15 Reserve) | 21,37 bis 23,40 s |
| 11 | McKennon allein auf dem Sitz | 82 (67 + 15 Reserve) | 40,87 bis 43,10 s |
| 12b | Green auf McKennons Schoß, Hände am Knüppel, über Wolken | 72 (57 + 15 Reserve) | 45,20 bis 47,10 s |

## 1. Bewegungsprobe (Pflicht vor dem Endlauf, gleicher Renderer EEVEE, halbe Auflösung)
```
cd youtube/short-p51-zwei-piloten/3d
blender -b -P scenes.py -- 5b frames12 0.35     # Aufsetzen
blender -b -P scenes.py -- 11 frames12 0.5      # Kopf dreht
blender -b -P scenes.py -- 12b frames12 0.5     # Flug, Koepfe drehen
```
Ergebnis: `render/probe5b_kontakt.png`, `render/probe11_kontakt.png`, `render/probe12b_kontakt.png` (4×3, von links nach rechts, von oben nach unten), Einzelbilder in `render/probe<szene>/`.
Prüfen: Propeller ist eine ruhige Scheibe, Gras und Boden flackern nicht, Räder stehen auf dem Gras, Arme des Mannes winken ruhig, keine Hand steckt im Körper, der gelbe Schnittrand flimmert nicht, Wolken ziehen gleichmäßig.

## 2. Endlauf (1080×1920, 30 B/s, EEVEE, 48 Samples)
```
blender -b -P scenes.py -- 5b eevee
blender -b -P scenes.py -- 11 eevee
blender -b -P scenes.py -- 12b eevee
```
Ergebnis: `render/s5b/f_0001.png … f_0076.png`, `render/s11/f_0001.png … f_0082.png`, `render/s12b/f_0001.png … f_0072.png`.
Ein abgebrochener Lauf setzt beim nächsten Aufruf fort (vorhandene Bilder bleiben). Für einen neuen Lauf den Ordner `render/s<szene>` vorher löschen.
Dauer auf dem MacBook: nicht gemessen.

## 3. Übergabe an den Schnitt
Kein MP4 nötig. Die drei Ordner `render/s5b`, `render/s11`, `render/s12b` zurücklegen; `src/render.py` liest die PNG und setzt "Reconstruction" und die Namen selbst.

## Sonstiges
- Einzelbild EEVEE in voller Größe: `blender -b -P scenes.py -- 12b preview 0.5` → `p/E12b_u050.png`
- Testbild Cycles (Container): `python3 scenes.py 12b still 0.5 34` → `p/S12b_u050.png`
- Nachweise für die Beschreibung (alle CC BY 4.0, verändert): "P-51 (Low Ploy)" von Terminal-NJ, "Soldier fully rigged character" von Bad boy for life (AnnonymousCreator), "WW2 Aviator Helmet" von Lazaro Acosta, alle Sketchfab. Luftbild am Horizont: © IGN BD ORTHO, Licence Ouverte 2.0
