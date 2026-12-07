# S9 "The answer" – final timing (render bundle)
2D SVG explainer (S2 look). renderAt(t), t = 0..131.57 s. Render: `bash render.sh` -> `../out/s9.mp4` (113.57 s = master len) + `../out/s9_end.mp4` (18.0 s outro + end screen).
Shots keep the approved v1 animation code. Each shot has warp anchors (WP in index.html) that move its internal beats onto the VO sentence onsets. The onsets come from silencedetect on the per-line wavs. Cards are timed directly in scene time.

## Timeline (scene-local s; VO from master-timing.json)
| Shot | t | VO | Visual |
|---|---|---|---|
| A | 0–16.2 | S9_01 0.5–15.56 | Hawaii map with accelerating hops. Card "QUEEN LILIʻUOKALANI / BUILT 1969" 2.2–4.3 ("Built in 1969" at 2.4). Counter "HAD FLOWN 89,680 CYCLES" from 4.75, counting 5.0–10.2. Takeoff/climb/landing loop. "SECOND-HIGHEST OF ANY 737" from 12.1 (spoken at 12.3) |
| B | 16.2–26.2 | S9_02 16.66 | Breathing cross-section, "1 CYCLE = 1 STRETCH", then the lap joint builds (GLUE ~22.8, RIVETS ~23.8). Cards 16.6 / 20.3 |
| C | 26.2–40.0 | S9_03 26.55 | Glue lets go 26.5, corrodes 29.6, rivets carry load 32.4, top view ~33.8–34.8, tiny cracks grow 34.8–36.8, card to 39.7 |
| D | 40.0–51.4 | S9_04 40.56 | Zipper 40.4, tooth highlight 41.6–45, link-up 45.0–46.8, seam opens 46.8–47.4, pull-back to 737 outline "OVER MAUI" 48.4 (spoken 49.0) |
| E | 51.4–63.0 | S9_05 51.96 | Test bar fills 52.4–56.8, design goal / ×2 around 57, N73711 marker 58.7, NO SALT AIR · NO CORROSION 59.0 |
| F | 63.0–71.2 | S9_06 63.6 | Night flashlight. AT NIGHT 63.5, outside skin card 66.0, MISSED circle 69.2 |
| G | 71.2–82.2 | S9_07 71.76 | System diagram, GAP ~74.2, whole system red 78.1 (spoken 78.1), board-member card 75.9 |
| H | 82.2–93.8 | S9_08 82.74 | World pulses, chips CORROSION / FATIGUE CRACKS ~87, "OLD JETS…" 89.6 |
| **M (new)** | 93.8–101.4 | S9_08b 94.38 | Capitol dome line drawing draws itself with a slow push-in. Law sheet "PUBLIC LAW 100-591 / AVIATION SAFETY RESEARCH ACT" slides up at 95.8 and is stamped "1988" at 96.8. Card "IN THE UNITED STATES · 1988 / CONGRESS PASSES A LAW" 95.8–98.0. Pan right (98.0–99.2) to a 737 outline with a yellow scan bar and inspection points: "AGING-AIRCRAFT RESEARCH", card "TO FUND RESEARCH INTO / AGING AIRCRAFT" 98.4–101.1 |
| I | 101.4–109.2 | S9_09 101.9–106.59 | Memorial card (typographic, plumeria). 2.6 s silent hold after the line |
| J | 109.2–113.57 | S9_10 109.69–112.57 | Subscribe: pop-in, cursor, click at 112.0 ("subscribe" spoken 111.7–112.6), SUBSCRIBED + bell until 113.57 |
| K | 113.57–116.57 | – | 3 s outro "ALOHA FLIGHT 243 / APRIL 28, 1988" (**outside master len**) |
| Lend | 116.57–131.57 | – | 15 s end screen, slots x170/x990 y330 760×428 (**outside master len**) |

## Length
Master len 113.57 ends 1.0 s after S9_10. The subscribe animation fits inside it. The outro and end screen need **18.0 s extra**, so the scene runs 131.57 s. The master's total_s3s9 = 418.0 = S9 end 400.0 + 18.0, which looks like the same 18 s. render.sh writes them as a separate file, s9_end.mp4.

Check frames (pruefbilder/*_final.jpg): 3.5 BUILT 1969 · 35.8 tiny cracks · 46.9 cracks linked · 96.8 Congress/law · 99.8 aging-aircraft research · 112.3 subscribed.
Sweep (sweep.js, 0–131.57 in 0.25 s steps): no JS errors. The only "off-screen" hits are labels that the M pan slides out of frame on purpose.
