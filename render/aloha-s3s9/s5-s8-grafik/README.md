# Aloha 243 · S5–S8 graphics, retimed to the final VO

One page (`index.html`) for all four scenes, `renderAt(t)`. With `?scene=S5|S6|S7|S8` (shot.js passes it via `Q`), t is scene-local.
Without it t = seconds from the start of S5 on the master timeline (S6 +61.85, S7 +112.67, S8 +150.35; scene gaps kept so the flight readouts stay continuous).
Timeline = `SHL` in index.html (scene-local), from `ton/master-timing.json` + silence detection in the per-line wavs (sentence onsets).

**Render (MacBook Pro):** `bash render.sh` → `../out/s5.mp4 s6.mp4 s7.mp4 s8.mp4` (or `bash render.sh S6`).
S6 also runs `../s6-landung-3d/render.sh` and splices the 3D clips in frame-exact with ffmpeg (graphics frames 0–161 | 3D A 276 f | graphics 438–707 | 3D B+C 240 f | graphics 948–end).
Lengths at 30 fps: S5 59.85 s → 1796 f (59.867 s) · S6 48.82 → 1465 f (48.833) · S7 35.68 → 1070 f (35.667) · S8 38.85 → 1166 f (38.867). (0.02 s rounding, cannot be finer at 30 fps.)
Check frames: `PORT=8854 Q="?scene=S8" GPU=0 node shot.js frames 17.5,22.5`. Preview: `index.html?scene=S6&t=20`.

## Timeline (scene-local seconds)
| Scene | Shot | Start–End | VO line(s) (onset) | Cue notes |
|---|---|---|---|---|
| S5 | S5_map | 0–12.2 | S5_01 0.5, S5_02 4.76 | radio box 4.5, text types 5.2–7.6 ("declares an emergency") |
| S5 | S5_nocontact | 12.2–22.0 | S5_03 12.54 | card NOTHING GETS THROUGH 16.6 (VO 16.8), "?" 18.1 (VO "no idea" 18.25) |
| S5 | S5_honda | 22.0–30.3 | S5_04 22.28 | |
| S5 | S5_becklin | 30.3–39.4 | S5_05 30.59 | push to back row until 34.7, vest card from 34.7 (VO "reads the life vest" 35.1), OVER AND OVER 37.5 (VO 37.6) |
| S5 | S5_debris | 39.4–44.9 | S5_06 39.69 | |
| S5 | S5_engine | 44.9–51.6 | S5_07 45.16 | engine fails ~46, ONE ENGINE · HALF A ROOF 47.1 (VO 47.0) |
| S5 | S5_strain | 51.6–59.85 | S5_08 51.96 | |
| S6 | S6_gear | 0–5.4 | S6_01 0.5 | |
| S6 | **3D A approach** | 5.4–14.6 | S6_02 5.63 | s6-landung-3d t 0–9.2; card AROUND 170 KNOTS 10.2 (VO "faster than normal" 10.7) |
| S6 | S6_touch | 14.6–23.6 | S6_03 15.88 | clock 1:57→1:58 at 16.0 (VO "At 1:58"), 13 MINUTES 17.1 (VO 17.2), touchdown ring 21.0 (VO "touches down") |
| S6 | **3D B+C touchdown/rollout** | 23.6–31.6 | S6_04 23.98 | mains 24.3, nose wheel 26.8 (VO 25.5–26.9), NOSE GEAR HOLDS card 27.2 (VO 27.3), stop 30.8 |
| S6 | S6_ph07 (first NTSB photo) | 31.6–39.6 | S6_05 32.33 | slow pan; carries the first ~1.8 s of the 4 s silent hold |
| S6 | S6_ph06 | 39.6–42.6 | (silence/wind) | slow push, NTSB photo 06 |
| S6 | S6_yes | 42.6–48.82 | S6_06 42.94 | YES. 42.9 · IT CAN FLY. 43.6 · THIS ONE DID. 46.8 (VO 46.9) |
| S7 | S7_triage | 0–9.1 | S7_01 0.5 | TRIAGE ON THE RUNWAY 4.5 (VO 4.6) |
| S7 | S7_vans | 9.1–16.0 | S7_02 9.41 | vans arrive from 12.4, card 12.7 (VO "tour companies" 12.8) |
| S7 | S7_count | 16.0–20.6 | S7_03 16.31 | |
| S7 | S7_mem | 20.6–35.68 | S7_04 20.96 | name 22.8 (VO 22.9), 58/37 YEARS 24.1 (VO 24.2), NEVER FOUND 29.4 (VO 29.5); 5 s quiet hold on the card to the end |
| S8 | S8_q | 0–6.2 | S8_01 0.5 | WHY DID THE ROOF TEAR OFF? word by word from 2.6 (VO 2.86) |
| S8 | S8_hole | 6.2–10.9 | S8_02 6.55 | BEYOND REPAIR |
| S8 | S8_apart | 10.9–14.9 | S8_02 "taken apart" 11.2 | |
| S8 | **S8_fleet (new)** | 14.9–25.0 | S8_02b 15.18 | 1985 photo of N73713, slow push toward the registration; INSPECTORS CHECK THE FLEET / MORE DAMAGED JETS 15.4–20.1; SISTER SHIPS N73712 · N73713 / SCRAPPED AS WELL 20.5 (VO "Two sister ships" 20.56); yellow box on the N73713 registration 20.9 |
| S8 | S8_sea | 25.0–29.6 | S8_03 25.29 | NEVER FOUND 26.3 |
| S8 | S8_board | 29.6–38.85 | S8_03 "While boarding" 30.9 | crack marker + A CRACK IN THE SKIN 30.8, SHE TOLD NO ONE 34.4 (VO 34.5), GAYLE YAMAMOTO 36.0 (VO 35.8–37.9) |

## Notes
- Approved look unchanged; only timing and cue points moved, plus the new S8_fleet shot. The flat S6_speed / S6_roll graphics still exist in the page (placeholders), but render.sh replaces them with the 3D renders.
- S6 hold: the 4 s silence after S6_05 is split across photo 07 (to 39.6) and photo 06 (39.6–42.6) to avoid 11 s on one photo; change SHL times if the hold must stay on 07 only.
- Earlier honesty notes (radio box is a summary, illustrative readouts, schematic seat map, photo 03 author still unconfirmed) still apply: see CREDITS.txt.
