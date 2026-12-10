# CDG 2000 reconstruction (Air France 4590 long video)

- `runway26r.py` – procedural runway 26R (BEA: 4,215 x 45 m, first 600 m tarmac, 7.5 m concrete slabs),
  ICAO markings, edge/centreline lights, sun 25.7.2000 14:42 UTC, empty `MARK_strip_slab152` (~1,740 m).
  Run: `blender -b -P runway26r.py -- out.blend [render.png]` or `python runway26r.py out.blend render.png` with bpy.
- `ortho/` – IGN historical orthophoto (Licence Ouverte 2.0, credit "IGN") of CDG south + Gonesse.
Label every shot "Reconstruction".
