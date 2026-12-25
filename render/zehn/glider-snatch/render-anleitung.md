# Render-Anleitung Glider Snatch, 3D-Szene Winde (MacBook Pro, Blender 5.x)
Ordner `youtube/short-glider-snatch/3d/` komplett kopieren (`scenes.py`, `model/c4fb0f24d55f4866a9669aa952dceaf3.glb`; fehlt das Modell, lädt das Skript es von Hugging Face). Sonst wird nichts gebraucht.
Ohne `blender` im PATH: `alias blender=/Applications/Blender.app/Contents/MacOS/Blender`

## 1. Bewegungsprobe (Pflicht, je 12 aufeinanderfolgende Bilder, EEVEE, halbe Größe)
```
cd youtube/short-glider-snatch/3d
blender -b -P scenes.py -- 11  frames12 0.2     # Rumpfwand blendet weg
blender -b -P scenes.py -- 12a frames12 0.4     # Haken fasst (Bild 13), Seil zieht sich gerade
blender -b -P scenes.py -- 12b frames12 0.45    # Trommel dreht, Bremsscheiben fahren zusammen
blender -b -P scenes.py -- 12c frames12 0.3     # Seil dehnt sich
```
Ergebnis: `render/probe<id>/m_####.png` und `render/probe<id>_kontakt.png` (4x3, links nach rechts, oben nach unten).
Prüfen:
- 11: Wand löst sich sauber auf, kein Rauschen, Boden tief unten zieht ruhig durch.
- 12a: Seil springt nicht, Stangen ziehen nach rechts aus dem Bild, Haken läuft am Kabel aus.
- 12b: Schnittflächen hell und einfarbig (nicht schwarz), Kanten flackern nicht, gelbe Wickel laufen von der Trommel weg nach unten, Orange wird heller.
- 12c: gelbe Marken wandern auseinander, Seil wird dünner, Propellerscheiben rauschen nicht.

## 2. Endlauf (1080x1920, 30 B/s, je 15 Bilder Puffer)
```
blender -b -P scenes.py -- 11  eevee
blender -b -P scenes.py -- 12a eevee
blender -b -P scenes.py -- 12b eevee
blender -b -P scenes.py -- 12c eevee
```
| Einstellung | Bilder im Schnitt | gerendert | Ausgabe |
|---|---|---|---|
| 11 Fahrt durch die Rumpfwand zur Trommel | 110 | 125 | render/s11/f_0001…0125.png |
| 12a Haken fasst die Schlaufe, Kabel läuft aus | 34 | 49 | render/s12a/f_0001…0049.png |
| 12b Trommel im Schnitt, Bremsscheiben innen | 75 | 90 | render/s12b/f_0001…0090.png |
| 12c Nylonseil dehnt sich | 54 | 69 | render/s12c/f_0001…0069.png |

Zusammen 333 Bilder. Fortsetzbar (vorhandene Bilder werden übersprungen); für einen neuen Lauf den Ordner `render/s<id>` löschen.
Einzelbild: `blender -b -P scenes.py -- 12b preview 0.8` ergibt `render/preview12b.png`.

## 3. Einsetzen
PNG-Ordner nach `/tmp/bau/glider-snatch/3d/render/` legen, dann im Container (Label "3D illustration" kommt automatisch dazu):
```
export SHORT=/tmp/bau/glider-snatch; cd $SHORT/prod
for s in 11 12a 12b 12c; do flock /tmp/bau/cpu0.lock python3 render.py $s; done
bash final.sh
```

## Hinweise
- Nachweis: "C-47 model: manilov.ap (Sketchfab), CC BY 4.0, modified". Winde, Hakenarm, Seil, Stangen und Segler sind selbst gebaut und vereinfacht.
- EEVEE wurde im Container NICHT geprüft (kein passendes Grafiksystem), nur Cycles-Standbilder. Die Bewegungsprobe ist deshalb wirklich nötig.
