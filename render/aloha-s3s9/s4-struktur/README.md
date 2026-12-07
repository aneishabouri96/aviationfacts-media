# S4 - FINAL VO TIMING (render bundle)
Scene length 53.14 s (master-timing.json). Render on the Mac: `bash render/aloha-s3s9/s4-struktur/render.sh` -> `render/aloha-s3s9/out/s4.mp4` (1594 frames @ 30 fps, 1920x1080, no audio).
`models -> ../../aloha-s1s2/ext/models` (737), `node_modules -> ../node_modules`.
Retime method: `renderAt(t)` takes final scene time and maps it through `warp()` (monotone cubic through anchors) onto the draft timeline, so the camera path stays velocity-continuous. Shot transitions keep ~1x speed; in-shot sections stretch/compress so events land on their words. Cards c5/c6 and c7/c8 swap points moved to match the VO.

## Final timeline (scene-local seconds)
| Shot | t | VO line (onset-end) | Key events |
|---|---|---|---|
| A balloon | 0-9.5 | S4_01 0.50-9.48 | card AT 24,000 FEET 1.0; roof opens 4.3 ("The moment the roof opens"), burst, card THE ROOF OPENS / THE AIR BURSTS OUT |
| B lift | 9.5-18.4 (move 9.5-11.4) | S4_02 10.58-18.77 | card CAN IT STILL FLY? 11.2; lift arrows ~11.6-13; LOWER FUSELAGE load path ~16.0 |
| C stiffness | 18.4-27.2 (move 18.4-20.4) | S4_03 19.87-27.42 | NO ROOF label 20.4, card WITHOUT THE ROOF 20.4; nose/tail flex from ~23 ("Without it...") |
| D beams + cable | 27.2-36.5 (move 27.2-29.0) | S4_04 28.53-36.21 | card FIVE FLOOR BEAMS BREAK 29.3; beams break 29.4-31.0; CONTROL CABLE label 31.4; card ...SNAPS ~33.0; cable snaps 35.0 |
| E roll | 36.5-44.0 (move 36.5-37.8) | S4_05 37.31-44.22 | card TAKES THE CONTROLS / CAPTAIN SCHORNSTHEIMER 37.8; roll + bank indicator; card ROLLING / LOOSE 40.0 |
| F descent | 44.0-53.14 (move 44.0-45.6) | S4_06 45.32-52.15 | pitch down ~45.3-47; card EMERGENCY DESCENT 46.0; altitude counter from 24,000 |

Final check frames: pruefbilder/s4_t*_final.jpg (5 burst, 16.5 lift + lower fuselage, 24.5 nose/tail hang, 30 beams breaking, 35.3 cable snapped, 41 rolling). JS-error/off-screen sweep (0.5 s steps): clean.
Weak: D's cable section runs at ~0.45x draft speed (31.4-35.0) so the snap lands on "snaps"; E's roll is ~0.75x speed. Both are slow continuous moves, review in the Mac render.

---
# S4 – "What still holds the airplane together?" (draft v1)

Explainer in x-ray style. The CC0 737-200 model (same file as ext/, `models/b737.glb`) is drawn with a fresnel "ghost" shader on a dark navy blueprint grid that scrolls with the flight. The cabin floor, floor beams, control cable, pressure volume and burst particles are extra geometry in aircraft space. Arrows, labels and gauges are an SVG overlay projected from 3D points. Cards use the S2 style (Barlow Condensed, yellow #FFCC00 bar, dark card). The label "RECONSTRUCTION · SIMPLIFIED" sits bottom right.
One continuous camera move runs through all six shots (velocity-continuous Hermite through keyframes), so there are no cuts.

Render: `cd s4 && Q= GPU=0 node shot.js frames 5.6,14.5` (check frames) · `node shot.js video s4.mp4 30 54` (full, on the Mac with GPU). Needs `node_modules` -> three 0.160 (symlink to /tmp/aw/node_modules, not copied).

## Timeline (VO not recorded yet: 2.5 words/s + 0.4 s per line)
| Shot | t (s) | VO line | Visual |
|---|---|---|---|
| A | 0.0–10.4 | "At this height … balloon … roof opens … takes everything loose" | 3/4 front-left view. The cabin pressure volume glows and breathes, with blue pressure arrows pushing outward. At 4.5 s the roof section opens (red torn edge, red hatching marks the missing part). Red arrows and abstract particles burst upward and aft. Cards: "AT 24,000 FEET / A PRESSURISED BALLOON" -> "THE ROOF OPENS / THE AIR BURSTS OUT". Label "ROOF SECTION GONE" |
| B | 10.4–21.2 | "So, can it still fly? Lift … wings … lower half" | High front view. The wings turn yellow and 8 lift arrows grow from both wings. From about 17.6 s the lower fuselage at the wing root lights up yellow, with arrows from the wings into it. Card "CAN IT STILL FLY? / LIFT COMES FROM THE WINGS" |
| C | 21.2–31.6 | "roof … keeps a fuselage stiff … nose and tail hang on the floor and lower skin" | Long-lens side view. Floor, beams and lower skin glow yellow. The nose and tail flex down (exaggerated, wobbling), with red down arrows. Labels NO ROOF / CABIN FLOOR / LOWER SKIN. Card "WITHOUT THE ROOF / NOSE AND TAIL HANG ON THE FLOOR" |
| D | 31.6–40.0 | "five floor beams … control cables … left engine, snaps" | Close-up into the opening. 5 beams break one after another (33.0–34.7 s): they turn red, split and sag, with a red ring at each. Then the camera dips below floor level. The yellow cable runs under the floor to the LEFT engine and snaps at 36.9 s (spark burst, ends recoil, red). Cards "FIVE FLOOR BEAMS BREAK", "CONTROL CABLE · LEFT ENGINE / SNAPS" |
| E | 40.0–46.4 | "Captain Schornstheimer takes the controls … rolls … loose" | Front 3/4 view. The aircraft rolls irregularly left and right (up to about ±17°). A bank indicator (bottom right) follows the roll. Cards "TAKES THE CONTROLS / CAPTAIN SCHORNSTHEIMER" -> "ROLLING LEFT AND RIGHT / THE CONTROLS FEEL LOOSE" |
| F | 46.4–54.0 | "emergency descent … freezing wind … too little oxygen" | Side view. The nose pitches down and the grid ground comes up. An altitude counter starts at 24,000 FT and runs down (to about 21,400 at the end of the shot), with a scrolling altitude tape. Card "FREEZING WIND · TOO LITTLE OXYGEN / EMERGENCY DESCENT" |

Check frames (pruefbilder/): 5.6 burst · 14.5 lift · 27 hanging on the floor · 34.6 beams breaking · 38.2 cable snapped · 44 rolling.

## Open questions / notes
- Roof opening: placed aft of the forward door to ahead of the wing (z 5.3–10.8 m, about 5.5 m = 18 ft), cut down to just above floor level on both sides. This is schematic and does not trace the exact NTSB outline.
- The 5 broken beams and the cable route (under the floor on the left side, out to the left engine) are schematic. Sources: Maui News 2018 (script source 6). The real route of the cable is not shown in detail.
- The descent rate is not a fact: the counter only shows "descent starts at 24,000 ft". The numbers on screen are compressed to fit screen time.
- The nose/tail flex is strongly exaggerated for readability. It says "simplified", but Arian may want even less.
- Weak spots: the wing root and belly fairing glow brighter than the rest (overlapping ghost surfaces). The under-floor cable shot (38 s) is busy. The particles are abstract dots, which is deliberate (no people or objects).
- Cards follow the script wording. "AT 24,000 FEET" comes from the S1/S2 facts.

## Credits
See CREDITS.txt. No photos are used in this scene.
