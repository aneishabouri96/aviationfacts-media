# Aloha 243 · S6 "Die Landung" – 3D landing shots (replace the flat S6_speed and S6_roll graphics)

One page, `index.html`, `renderAt(t)` with **local** t = 0 … 17.2 s, 1920x1080, 30 fps. Built from copies of ext/ (livery, haze) and s3/ (roof clip shader, petals, seats, passengers). `src/` holds the parts, `src/build.sh` concatenates them into index.html.
- Check frames: `PORT=8851 GPU=0 node shot.js frames 1.5,10` (needs `node_modules` symlink -> /tmp/aw/node_modules, three r160 + playwright)
- Videos on the Mac (GPU): `node shot.js video s6_approach.mp4 30 9.2` · `node shot.js video s6_touchdown.mp4 30 17.2 9.2` (args: fps, end, start)
- About 1–1.5 s per frame on the container CPU, so the Mac render is quick.

## Shots (local time) and where they go in the S5–S8 timeline
| Local t | Shot | Replaces in S5–S8 (index.html, t from start of S5) | VO line | Picture |
|---|---|---|---|---|
| 0.0–9.2 | A approach | **S6_speed 61.2–70.4** (same length; local 0 = 61.2) | "The captain finds that the airplane gets harder to control as it slows. He comes in faster than normal, around 170 knots." | Chase camera behind-right and above. Gear down, roof opening with seated passengers, left engine dead (heat haze only on the right engine). The jet crabs ~4.5° into the trade wind and wobbles in roll/pitch. It is over Maalaea Bay, ~7 NM out at ~2,300 ft, and crosses toward the south shore of the isthmus. The camera tilts up during the shot to show the cane fields, the West Maui mountains (left) and Kahului Bay at the horizon. SPEED readout + speed tape settle from 176 to 170 KT. Cards (bottom left, S2 style): THE SLOWER IT FLIES / THE HARDER TO CONTROL (0.4–4.4), then FASTER THAN NORMAL / AROUND 170 KNOTS (from 4.8). |
| 9.2–13.8 | B touchdown | **S6_roll 77.2–81.8** (local 9.2 = 77.2) | "The main wheels hit. Then the nose comes down." | Low tracking camera left of runway 2, moving from front-left 3/4 to profile. The jet comes in nose-high in the flare, main wheels touch at local 9.9 (= 77.9), with a tyre smoke puff, a small gear bounce and decrab. The nose lowers from 11.5 and the nose wheel touches at 12.4 (= 80.4), followed by a small nose-gear compression bounce. Haleakala slope with its afternoon cloud belt behind. SPEED counts down from 170. |
| 13.8–17.2 | C rollout | **S6_roll 81.8–85.2** | "The nose gear holds. The 737 rolls to a stop." | High rear-left chase. You see into the open cabin from above, the runway ahead, the plane decelerating, stopped at local 16.4 (= 84.4), then a short hold. Card THEN THE NOSE COMES DOWN / THE NOSE GEAR HOLDS from local 12.8 (= 80.8) to the end. SPEED counts down to 0 KT. |

Unchanged in S5–S8: S6_gear (56.0–61.2, gear panel) and S6_touch (70.4–77.2, map + 1:57 → 1:58 PM clock + 13 MINUTES card). Edit order: S6_gear → **3D A** → S6_touch → **3D B+C** → S6_ph07 ….
In the S5–S8 page itself nothing was changed (approved version stays); the editor simply lays the two 3D clips over the S6_speed and S6_roll slots. If the VO timing changes, only `SH` / `TD` / `TSTOP` in `src/shots.js` need moving.

## Check frames (pruefbilder/)
01 A t1.5 (over the sea, coast ahead) · 02 A t7.5 (tilted up: fields, West Maui, Kahului Bay, 170 KT) · 03 B t10 (main wheels just down, tyre smoke) · 04 B t12.6 (nose gear on the runway) · 05 C t14.6 (rollout, card) · 06 C t16.8 (stopped, 0 KT)

## Geography / honesty notes
- The real final to RWY 2 runs over the Maalaea Bay shore and then about 10 km of central-Maui cane fields. So the "over the sea" part is shot A, ~7 NM out. The touchdown happens over land, with the sea (Kahului Bay) only ~400 m past the far end of the runway.
- Terrain is procedural and approximate: the coast outline, field pattern, town patch and mountain shapes are not traced from maps. West Maui is placed ~16 km west (Pu'u Kukui 1,764 m) and Haleakala's summit ~27 km SE (3,055 m), in the right directions. Runway 2/20 is drawn 7,000 x 150 ft with FAA precision markings. Taxiway, apron and buildings are generic, not the 1988 layout.
- Sun is set for ~2 PM local in late April (WSW, ~55° up).
- Time is compressed: the rollout from 170 kt to a stop takes 6.5 s here (≈285 m). In reality it would be ~30 s and over 1 km.
- Touchdown/approach speed: 170 kt per the script. Readout values other than 170 are illustrative. The crab angle and wobble are illustrative too.
- The left engine is shown as quit: no heat haze, no other effects. The fan is not visibly windmilling/stopped.
- Landing gear = the model's own gear meshes (shown via a clip of the 'aerial_atc' mesh). The nose gear bay is closed with a skin patch, so there are no open gear doors.
- Passengers are the stylised S3 proxies (small in frame, fine from outside).

## Weak points
- Ground textures are procedural. They are convincing from the air (A) and at runway level, but the grass/fields far beyond the runway in B/C are soft and smeary (it reads a bit like motion blur).
- Clouds are soft billboards: acceptable, but less real than the volumetric clouds in ext/.
- Haleakala reads as a smooth green slope (a "hint", as asked), with little surface detail.
- Tyre smoke is a modest puff. The tracking camera leaves it behind quickly, so it is only clearly visible around local 9.9–10.4.
- No motion blur (stills look sharp; at 30 fps the ground streams fast in B).

## Retimed placement (final VO, master-timing.json)
Rendered by `render.sh` here → `../out/s6_3d_A.mp4` (t 0–9.2, 276 frames) and `../out/s6_3d_BC.mp4` (t 9.2–17.2, 240 frames); `../s5-s8-grafik/render.sh S6` calls it and splices:
A at S6-local 5.4–14.6 (VO S6_02 at 5.63; card AROUND 170 KNOTS lands at 10.2, VO "faster than normal" 10.7) · B+C at S6-local 23.6–31.6 (VO S6_04 at 23.98: mains 24.3, nose wheel 26.8, NOSE GEAR HOLDS card 27.2, stop 30.8). The page itself is unchanged.
