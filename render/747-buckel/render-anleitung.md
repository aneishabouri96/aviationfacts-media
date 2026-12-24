# Render-Anleitung 747-Buckel, 3D-Szenen 10 und 17 (MacBook Pro, Blender 5.x)

Ordner: `youtube/short-747-buckel/3d/` (enthält `scenes.py` und `model/…glb`; fehlt das Modell, lädt das Skript es beim ersten Lauf von Hugging Face).
Wenn `blender` nicht im PATH ist: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`

## 1. Bewegungsprobe (Pflicht vor dem Endlauf, gleicher Renderer EEVEE, halbe Auflösung)
```
cd youtube/short-747-buckel/3d
blender -b -P scenes.py -- 10 frames12 0.3    # 12 Bilder ab 30 % der Fahrt (Gelb blendet ein)
blender -b -P scenes.py -- 17 frames12 0.5    # 12 Bilder in der Mitte (Nase schwenkt)
```
Ergebnis: `render/probe10/m_0034…0045.png` + `render/probe10_kontakt.png`, `render/probe17/m_0055…0066.png` + `render/probe17_kontakt.png` (Kontaktbogen 4×3, von links nach rechts, von oben nach unten).
Prüfen: Kamera läuft ruhig, Gelb kommt sanft, Nase schwenkt nach oben, Boden flackert nicht. Dauer je etwa 1 Minute.

## 2. Endlauf
```
blender -b -P scenes.py -- 10 eevee
blender -b -P scenes.py -- 17 eevee
```
Ergebnis: PNG-Folgen 1080×1920, 30 fps
- `render/s10/f_0001.png … f_0123.png` (123 Bilder = 3,6 s + 0,5 s Puffer = 4,1 s)
- `render/s17/f_0001.png … f_0120.png` (120 Bilder = 3,5 s + 0,5 s Puffer = 4,0 s)

Ein abgebrochener Lauf setzt beim nächsten Aufruf fort (vorhandene Bilder werden nicht überschrieben). Für einen neuen Lauf den Ordner `render/s10` bzw. `render/s17` vorher löschen.
Erwartete Dauer auf dem MacBook Pro: je Szene etwa 3–8 Minuten (EEVEE, 64 Samples, ~20 s Aufbau). Szene 17 etwas langsamer (Raytracing, Boden, Schatten).

## 3. MP4 erzeugen (ffmpeg, ggf. `brew install ffmpeg`)
```
ffmpeg -framerate 30 -i render/s10/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 render/s10.mp4
ffmpeg -framerate 30 -i render/s17/f_%04d.png -c:v libx264 -pix_fmt yuv420p -crf 16 render/s17.mp4
```
Erwartet: `render/s10.mp4` 4,1 s, `render/s17.mp4` 4,0 s, beide 1080×1920, 30 fps. Prüfen: `ffprobe render/s10.mp4`.

## Sonstiges
- Einzelbild EEVEE zur Kontrolle: `blender -b -P scenes.py -- 17 preview 1` → `render/preview17.png`
- Testbild im Container (nicht auf dem Mac nötig): `python3 scenes.py 10 still 0 50` → `p/S10_u000.png` (Cycles, 24 Samples)
- Nachweis Modell: "747 model: manilov.ap (Sketchfab), CC BY 4.0, modified"
