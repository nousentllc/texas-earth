# Texas Earth

An open, browser-based 3D globe for Texas siting and land work, built on CesiumJS and public government data. No API keys and no build step: it's one `index.html`.

**Live:** https://nousentllc.github.io/texas-earth/

## What it does

- **Imagery:** USGS National Map imagery nationwide, plus the TxGIO historical series for all of Texas (TOP 1996 → NAIP 2022, 60 cm), 6-inch StratMap regional imagery, and county historic aerials back to the 1940s. Color-infrared toggle on 4-band sets.
- **Land:** TxGIO StratMap parcels (click for owner, address, legal description and appraised values), original land surveys and abstracts, subdivisions (RRC/GLO), and 2026 building footprints.
- **Energy:** HIFLD transmission lines colored by voltage (via DOE NETL), HIFLD substations, EIA power plants sized by MW and colored by fuel, ISO/RTO boundaries, RRC oil and gas wells, and pipelines.
- **Environmental:** FEMA flood hazard zones, USFWS NWI wetlands, TxGIO hydrography and watersheds, and USGS shaded relief.
- **Terrain:** 3D elevation from AWS Terrain Tiles (USGS 3DEP/NED, SRTM), with exaggeration.
- **Your data:** open KMZ, KML, GeoJSON, GPX, CZML, zipped shapefiles and CSVs with lat/lon columns.
- **Tools:** placemarks, path and area measurement (mi/ft/ac or metric), "My places" export to KML or GeoJSON, place and coordinate search, and screenshots.

## Running locally

Serve the folder over http. Browsers won't run Cesium's module workers from `file://`.

```
python3 -m http.server 8000   # then open http://localhost:8000/
```

## Data caveats

All layers are read live from public services (TxGIO, USGS, USDA/NAIP, RRC, FEMA, USFWS, DOE NETL/HIFLD, EIA, NASA GIBS, EOX, OpenStreetMap Nominatim). Public infrastructure datasets lag reality: the HIFLD substation layer is a 2021 edition, and some lines and stations are missing. Verify against utility, ISO or county records before relying on any layer for a decision. Parcel data comes from county appraisal districts and is not a title record.

© Nous Enterprises LLC. Data © respective providers; see credits in the app.
