# AF4590 long video, part 3 (countdown): graphics and photo clips

All clips 1920x1080, 30 fps, bt709, NO clock burned in. VO times refer to stimme-teil3-george-platzhalter-v3.mp3.

| Clip | VO v3 start-end (s) |
|---|---|
| 3.1a-cockpit-tuer | 0-8.8 |
| 3.1b-marty | 8.8-19.4 |
| 3.1d-windsurf | 19.4-31.4 |
| 3.1e-marcot | 31.4-39.8 |
| 3.1f-jardinaud | 39.8-46.3 |
| 3.1h-bahn26r (incl. radio call) | 46.3-58.2 |
| 3.1i-fbtsc | 58.2-64.0 |
| 3.2a-cvr | 64.0-72.6 |
| 3.2c-kraftstoff | 72.6-80.4 |
| 3.2d-fbtsc-1975 | 80.4-87.2 |
| 3.2e-fbtsc-2000 | 87.2-95.6 |
| 3.2f-v1vr | 95.6-111.8 |
| (3D thrust reverser engine 2) | 111.8-129.1 |
| 3.3a-ladeblatt | 129.1-145.8 |
| (3D ground scenes, line-up, take-off roll) | 145.8-276.3 |
| 3.9-karte (teil0-3, concat in order) | 276.3-373.3; 3D air shots (hook thread) replace 342.0-353.8 and 359.8-369.1 |

Clock: af4590-teil3-uhr-overlay.webm (VP9 with alpha, 0-373.3 s on the same VO timeline). Decode with `-c:v libvpx-vp9 -i af4590-teil3-uhr-overlay.webm` and `overlay=0:0`.
Clock times: src/clock3.py ANCHORS (VO second -> local time); edit and re-run src/clock_overlay.py.
Licences: LIZENZEN.md.
