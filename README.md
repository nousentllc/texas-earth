# Texas Earth

An open, browser-based 3D globe for Texas siting and land work, built on CesiumJS and public government data. No API keys and no build step: it's one `index.html`.

**Live:** https://nousentllc.github.io/texas-earth/

## What it does

- **Imagery:** USGS National Map imagery nationwide, plus the TxGIO historical series for all of Texas (TOP 1996 → NAIP 2022, 60 cm), 6-inch StratMap regional imagery, and county historic aerials back to the 1940s. Color-infrared toggle on 4-band sets.
- **Land:** TxGIO StratMap parcels (click for owner, address, legal description and appraised values), original land surveys and abstracts, subdivisions (RRC/GLO), and 2026 building footprints.
- **ERCOT interconnection queue:** every active large-generator project in ERCOT's monthly GIS Report (about 1,750 projects, roughly 450 GW). Filter by technology, stage (IA signed, FIS complete, energized) and MW. Projects are placed at their POI substation by name match against HIFLD and OpenStreetMap; where the POI isn't in public data (often a new switching station), they sit hollow at the county center.
- **Energy:** HIFLD transmission lines colored by voltage (via DOE NETL), HIFLD substations, EIA power plants sized by MW and colored by fuel, ISO/RTO boundaries, RRC oil and gas wells, and pipelines.
- **Environmental:** FEMA flood hazard zones, USFWS NWI wetlands, TxGIO hydrography and watersheds, and USGS shaded relief.
- **Terrain:** 3D elevation from AWS Terrain Tiles (USGS 3DEP/NED, SRTM), with exaggeration.
- **Your data:** open KMZ, KML, GeoJSON, GPX, CZML, zipped shapefiles and CSVs with lat/lon columns.
- **Tools:** placemarks, path and area measurement (mi/ft/ac or metric), "My places" export to KML or GeoJSON, place and coordinate search, and screenshots.

## Refreshing the ERCOT queue

`data/ercot_queue.json` is rebuilt from the latest ERCOT GIS Report (published early each month) by `tools/build_ercot_queue.py`:

```
pip install openpyxl && python3 tools/build_ercot_queue.py
```

## Desktop app

`desktop/` wraps the same page in a small native app ([Tauri](https://tauri.app)), using the system's built-in web engine: about 8–10 MB, no browser and no local server needed, and the 3D engine is bundled rather than loaded from a CDN. Imagery and layers still stream from the internet. In the app, exports open a native Save dialog.

**Download:** the [Releases](https://github.com/nousentllc/texas-earth/releases) page has installers for macOS (Apple Silicon `aarch64` / Intel `x64` .dmg), Windows (.msi / setup .exe) and Linux (.deb / .rpm / .AppImage). The builds are not code-signed. On macOS, right-click the app and choose **Open** the first time, or run `xattr -cr "/Applications/Texas Earth.app"`. On Windows, choose **More info → Run anyway** in SmartScreen.

**Build it yourself:** install [Rust](https://rustup.rs) and Node 20+, then:

```
cd desktop && npm install && npm run build
```

GitHub Actions (`.github/workflows/desktop-release.yml`) rebuilds the installers whenever the app's files change on `main` and attaches them to the release `desktop-v<version>`. Bump `version` in `desktop/src-tauri/tauri.conf.json` to start a new release.

## Running locally

Serve the folder over http. Browsers won't run Cesium's module workers from `file://`.

```
python3 -m http.server 8000   # then open http://localhost:8000/
```

## Data caveats

All layers are read live from public services (TxGIO, USGS, USDA/NAIP, RRC, FEMA, USFWS, DOE NETL/HIFLD, EIA, NASA GIBS, EOX, OpenStreetMap Nominatim). Public infrastructure datasets lag reality: the HIFLD substation layer is a 2021 edition, and some lines and stations are missing. Verify against utility, ISO or county records before relying on any layer for a decision. Parcel data comes from county appraisal districts and is not a title record.

© Nous Enterprises LLC. Data © respective providers; see credits in the app.
