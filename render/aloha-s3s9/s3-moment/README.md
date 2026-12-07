# S3 "The moment" - FINAL VO TIMING (render bundle)
Scene length 38.09 s (master-timing.json). Render on the Mac: `bash render/aloha-s3s9/s3-moment/render.sh` -> `render/aloha-s3s9/out/s3.mp4` (1143 frames @ 30 fps, 1920x1080, no audio).
One `node shot.js video` call renders everything: shot C is `cockpitpov/index.html`, embedded as a same-origin iframe; the main `renderAt(t)` calls `iframe.contentWindow.renderAt(t-20.1)` synchronously before the screenshot, and `window.ready` waits until the iframe has loaded its models (checked frame-by-frame with shot.js in the container).
Links (relative, for git): `models -> ../../aloha-s1s2/ext/models` (737), `cockpitpov/models -> ../../../aloha-s1s2/s1/models` (seat s1.glb + hi/ scans), `cockpitpov/fonts -> ../fonts`, `node_modules -> ../node_modules` (render.sh installs three@0.160.0 + playwright into render/aloha-s3s9/).

## Final timeline (scene-local seconds)
| Shot | t | VO line (onset-end) | Picture |
|---|---|---|---|
| A ext_crack | 0.0-7.4 | S3_01 1.00-6.67 "Then a loud whoosh. On the left side, just behind the cockpit, the skin splits open." | crack starts at 1.0 s with the line, runs aft until 2.15 s, opens 2.4-6.0 s (flaps, flaking, vapour), circumferential crack 4.0-5.8 s, slow dolly in |
| B ext_peel | 7.4-20.1 | silent hold 6.67-11.77; S3_02 11.77-19.24 "...eighteen feet of the upper fuselage is gone. Ceiling, walls, overhead bins." | roof lid peels at 8.0 s, torn loose 8.62 s, tumbles away; break-up complete ~10 s (inside the silent hold); camera rises over the open cabin until 20.1 s |
| C cockpit POV | 20.1-26.5 | S3_03 20.34-25.67 "The cockpit door is ripped away. Where the cabin should be, the pilots see blue sky." | iframe page; door torn off at 20.55 s; blue sky over rows 1-6; dip to dark 26.2-26.85 |
| D seat map | 26.5-31.3 | S3_04 26.77-30.72 "Every passenger is seated, belts fastened. That will matter." | card EVERY PASSENGER / SEATED, BELTS FASTENED from 27.3 s |
| E row 5 | 31.3-38.09 | S3_05 31.82-37.09 "Chief flight attendant Clarabelle Lansing is standing in the aisle near row five." | marker AISLE · ROW 5, card CHIEF FLIGHT ATTENDANT / CLARABELLE LANSING from 32.0 s; map keeps drifting |

Final check frames: pruefbilder/s3_t*_final.jpg (1.5 crack start, 8.35 lid peeling, 12.5 open cabin on S3_02, 20.9 door gone on S3_03, 28.5 seat map, 33.5 row 5). JS-error sweep over the timeline: clean.
Weak: B is now 12.7 s (camera rise over the open cabin stretched to cover S3_02); motion there is a slow continuous crane, review on the Mac render. Everything else as in the v2 notes below.

---
# S3 "The moment" (script 1:10-2:10) - draft v2 (7.12., producer feedback on crack, break-up, cockpit POV)

Single page, `renderAt(t)` with scene-local t = 0 ... 34.6 s, 1920x1080, 30 fps.
Run: symlink `node_modules` -> the shared three.js/playwright node_modules (three r160), then
`PORT=8831 GPU=0 node shot.js frames 6.4,8.4` (CPU) or `node shot.js video s3.mp4 30 34.6` (MacBook, GPU).
Everything is one timeline (no ?shot= switch needed). "RECONSTRUCTION" label bottom right throughout.
Shot C is a separate page `cockpitpov/index.html` (derived from S1) that the main page embeds as an iframe and drives with `renderAt(t-16)`; the screenshot captures it, so one `node shot.js video` call still renders the whole scene. `?noC` skips loading it (fast tests of A/B/D/E).
**cockpitpov/ needs** `node_modules` (symlink, as above) and `models/` = the S1 models (`seat/s1.glb`, `hi/*.glb`, ~110 MB, not copied here): symlink or copy `3d/s1-kabine/models` to `cockpitpov/models`. Standalone test: `cd cockpitpov && GPU=0 node shot.js frames 0.7,4` (shot-local t 0..7).

## Shots / timeline (VO not recorded yet: 2.5 words/s + 0.4 s gap)
| Shot | t (s) | VO line | Picture |
|---|---|---|---|
| A ext_crack | 0.0-7.4 | L1 0.8-7.2 "Then a loud whoosh. On the left side, just behind the cockpit, the skin splits open." (16 w) | v2: close front-left 3/4, slow dolly in (ends ~6 m from the seam). 2.6 s: a hairline crack appears in the upper rivet row of the lap joint above the windows (left side, starts just aft of the forward entry door) and runs aft ~5.7 m in fast stick-slip jumps (done by 3.75 s). Then it opens irregularly (hairline to ~2-5 cm), dark gap with a bright upper lip / shadowed lower lip, skin bulging out around it, paint flaking to bare metal and primer at the edges, 24 small skin flaps lifting, rivet heads and paint chips popping off, faint vapour jets. 5.4-6.9 s: circumferential crack forms at the front end, from the seam up over the crown and down towards the floor. Small camera shudder. |
| B ext_peel | 7.4-16.0 | L2 7.6-15.2 "In a fraction of a second, about eighteen feet of the upper fuselage is gone. Ceiling, walls, overhead bins." (19 w) | v2: wider from left/aft/high. At 8.0 s ONE big section (~5.5 m: roof + upper walls, left side down to the crack, right side to window level) peels open from the front seam backwards like a lid (fold line runs aft, 0.04-0.6 s), folds back over the fuselage, rips loose at the aft seam at 8.62 s and tumbles away aft as one crumpled piece. The lower left wall strip (below the crack) follows as 2 trailing fragments that swing out and blow away; insulation/lining/paper debris + short decompression fog. Remaining edges: jagged bent metal petals, bare-metal rims, insulation fringe. Then the camera rises over the open cabin as in v1. |
| C cockpit POV | 16.0-23.0 | L3 16.0-22.4 "The cockpit door is ripped away. Where the cabin should be, the pilots see blue sky." (16 w) | v2, rebuilt from the S1 cabin (S1 seat model + S1 photogrammetry passengers, S1 materials, bokeh): camera on the flight deck centre line behind the pilots' seats, looking aft at the cockpit bulkhead (door frame with trim channels, hinges, strike, header light, circuit-breaker panel, fire extinguisher, folded observer seat, oxygen box, placard). Door closed, torn off at 16.45 s and sucked aft/up out of the opening. Through the frame: roofed entry area (L1 door, galley), then rows 1-6 under open blue sky, jagged torn front face of the remaining cabin with insulation fringe, the fin edge-on above it, paper/insulation streaming aft. Shake, slow push towards the doorway (fov 46->38). Passengers braced with heads down (nobody faces the camera); row 1 only window seats occupied (hidden by the frame, avoids the cropped-arm scan edges up close). Dip to dark 22.7-23.3. |
| D seat map | 23.0-27.8 | L4 23.0-26.6 "Every passenger is seated, belts fastened. That will matter." (9 w) | Top-down schematic cabin (S2 style): outline draws on, seats pop in, ~90 occupied seats get a belt line, open section (rows 1-6, "ROOF TORN AWAY · ABOUT 18 FT") fades in. Card: EVERY PASSENGER / SEATED, BELTS FASTENED. Slow continuous zoom. |
| E row 5 | 27.8-34.6 | L5 28.0-33.2 "Chief flight attendant Clarabelle Lansing is standing in the aisle near row five." (13 w) | Same map keeps drifting toward row 5: yellow pulsing marker in the aisle at row 5 + label AISLE · ROW 5, card CHIEF FLIGHT ATTENDANT / CLARABELLE LANSING. No figure, nothing depicting what happened to her. ~1.4 s hold at the end. |

VO-driven length is ~34.6 s; the script slot says 60 s. If the edit needs more air, the easiest stretch points are: hold the open-cabin top view (B end), let C breathe 2-3 s (wind), and a longer silent hold on E (the marker) before S4.

## Check frames (pruefbilder/)
v2: s3_t3.3_v2 (hairline crack running along the rivet seam), s3_t6.8_v2 (crack open: flaps, bulge, flaking, circumferential crack at the front), s3_t8.35_v2 (one-piece lid peeling back), s3_t8.8_v2 (lid torn loose, tumbling aft; trailing fragment), s3_t16.7_v2 (cockpit door being ripped away), s3_t20_v2 (cockpit POV, blue sky over rows 1-6).
v1 (unchanged shots D/E still valid): s3_t14.6, s3_t26, s3_t32. v1 frames s3_t6.4, s3_t8.4, s3_t20 are superseded.

## Weak points / open questions (v2)
- Crack: shader-based on the skin (no real geometry gap except the flaps); from this distance the rivet pops are only 1-2 px specks, vapour jets are faint against the white skin (visible mainly against the sky). Flaps are small and fairly regular in size.
- Lid: peel/fold is a procedural bend (one fold line), crumple is noise; it reads as one sheet, but thin (no visible skin thickness or frames on the edges). The lining/bins in the hole vanish at the moment of break-up (covered by debris and fog).
- Cockpit POV: bulkhead + fittings are simple procedural shapes (good at this blur level, not hero-detail); remaining aft cabin interior is a flat grey; no pilots in frame (camera behind their seats). Scans are rigid, so "braced" = whole upper body bowed; one woman at frame right shows her face looking down.
- The exterior shots still use the stylised passenger proxies (small, seen from above in B); only C uses the scans.
- Motion checked only via stills (no video on CPU): door trajectory, lid timing (0.6 s peel) and the fold should be reviewed in the Mac render.
- Real sequence of the break-up is not documented in detail; the one-piece lid follows the producer's note. Seat map is schematic (see v1 notes): rows 1-6 under the opening, consistent with C.
- v1 notes still valid: jagged tear outline procedural (not traced from NTSB photos), seat map not to scale.

## Credits
See CREDITS.txt (737 model CC0; rest procedural/own work).
