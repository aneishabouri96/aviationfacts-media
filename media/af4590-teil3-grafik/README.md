# AF4590 long video, part 3 (countdown): graphics and photo clips

All clips 1920x1080, 30 fps, bt709, NO clock burned in. VO times refer to stimme-teil3-george-platzhalter-v1.mp3.

| Clip | VO start-end (s) |
|---|---|
| 3.1a-cockpit-tuer | 0-6 |
| 3.1b-marty | 6-11.6 |
| 3.1c-marty2 | 11.6-16.6 |
| 3.1d-windsurf | 16.6-28.6 |
| 3.1e-marcot | 28.6-37 |
| 3.1f-jardinaud | 37-43.5 |
| 3.1g-funk | 43.5-49.2 |
| 3.1h-bahn26r | 49.2-55.4 |
| 3.1i-fbtsc | 55.4-61.2 |
| 3.2a-cvr | 61.2-66 |
| 3.2b-cockpit | 66-69.8 |
| 3.2c-kraftstoff | 69.8-77.6 |
| 3.2d-fbtsc-1975 | 77.6-84.4 |
| 3.2e-fbtsc-2000 | 84.4-92.8 |
| 3.2f-v1vr | 92.8-109 |
| (3D thrust reverser engine 2) | 109-126.3 |
| 3.3a-ladeblatt | 126.3-143 |
| (3D ground scenes, line-up, take-off roll) | 143-283 |
| 3.9-karte (teil0-3, concat in order) | 283-383 |

Clock: af4590-teil3-uhr-overlay.webm (VP9 with alpha, 0-383 s on the same VO timeline). Decode with `-c:v libvpx-vp9 -i af4590-teil3-uhr-overlay.webm` and `overlay=0:0`.
Clock times: src/clock3.py ANCHORS (VO second -> local time); edit and re-run src/clock_overlay.py.
Licences: LIZENZEN.md.
