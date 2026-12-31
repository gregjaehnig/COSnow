#!/usr/bin/env bash
# Rebuild dist/index.html (all tabs) from live data. Run from the repository root.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p data dist
python3 scripts/fetch.py     # OpenSnow pages, resort terrain status pages, snow data
python3 scripts/norm.py      # every resort's lifts and trails into data/status.json
python3 scripts/alerts.py    # watch-list alerts (content/alerts.json)
python3 scripts/openings.py  # log lifts and trails seen open for the first time (history/)
python3 scripts/watch.py     # opening sentences in resort reports; comments on an open "Watch <resort> today" issue
python3 scripts/geo.py       # Mondays: fresh trail and lift lines from OpenSkiMap into geo/
python3 scripts/build.py     # match trail names to the map geometry in geo/
python3 scripts/render.py    # one cropped SVG map per open resort
python3 scripts/nws.py       # log the National Weather Service snowfall forecast (history/forecast_nws.csv)
python3 scripts/openmeteo.py # log the GFS and ECMWF snowfall forecasts from Open-Meteo (history/forecast_om.csv)
python3 scripts/weather.py   # snow forecast and history rows
python3 scripts/best.py      # best-bet ranking for today and tomorrow
python3 scripts/research.py  # Research tab: snow crystal science with this morning's forecast
python3 scripts/roads.py       # CDOT incidents and road conditions (needs COTRIP_API_KEY)
python3 scripts/traveltimes.py # log CDOT I-70 travel times (needs COTRIP_API_KEY)
python3 scripts/floyd.py     # once a day: CDOT's Floyd Hill dashboards, updates, satellite picture, cameras (history/floyd*)
python3 scripts/floydtab.py  # Floyd Hill tab
python3 scripts/roadwatch.py   # comments on an open "Watch I-70 today" issue with new closures, incidents and delays
python3 scripts/extras.py    # snow stake webcams and I-70 traffic tab
python3 scripts/histlog.py   # daily logs for later comparison (history/*.csv)
python3 scripts/forecastgraphic.py # Research: do the forecasts run high or low? one view per season
python3 scripts/scorecard.py # forecast scorecard for the snow tab
python3 scripts/snotel.py || echo "WARN snotel"   # Snowpack tab: this winter against every SNOTEL winter (one small request a day)
python3 scripts/ratio.py || echo "WARN ratio"   # Research: how fluffy the snow will be, why, and how that forecast has done
python3 scripts/timeheight.py || echo "WARN timeheight"   # Research: the air above the mountains, hour by hour (one request every eleven hours)
python3 scripts/photos.py     # save a copy of each openly licensed history photo into photos/
python3 scripts/snowpeople.py # History: the people behind snow and avalanche science
python3 scripts/historytab.py # resort histories from content/history.json
python3 scripts/page.py      # assemble dist/index.html
cp site/manifest.webmanifest site/sw.js site/icon-180.png site/icon-192.png site/icon-512.png dist/
echo "Built dist/index.html"
mkdir -p dist/photos && cp photos/* dist/photos/ 2>/dev/null || true
cp -r photos/floyd dist/photos/ 2>/dev/null || true   # served with the page; kept once in photos/, not committed twice
cp history/timeheight.json dist/timeheight.json 2>/dev/null || true
mkdir -p dist/snotel && cp data/snotel/*.json dist/snotel/ 2>/dev/null || true
