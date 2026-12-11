# Data sources (all IGN, Licence Ouverte 2.0 / Etalab: credit "Source: IGN")
- city.json: BD TOPO V3 `batiment` (WFS data.geopf.fr), filtered to buildings that existed in 2000 by comparing the 2000 orthophoto with today's (classify_city.py)
- veg.json: BD TOPO V3 `zone_de_vegetation`
- dem17.bil / dem14.bil: RGE ALTI via WMS-R `ELEVATION.ELEVATIONGRIDCOVERAGE.HIGHRES`, float32 grids
  - dem17: 2400x840, lon 2.44-2.62 E, lat 48.975-49.017 N
  - dem14: 1400x1000, lon 2.24-2.86 E, lat 48.835-49.14 N
