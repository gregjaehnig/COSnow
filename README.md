# Colorado open terrain and snow

Builds one page with seven tabs:

- **Open terrain**: a map per open Colorado resort, cropped to the trails the resort lists as open, with a ski pass filter (Epic, Ikon, Indy, Independent).
- **New openings**: lifts and runs seen open for the first time, newest first. The log lives in `history/` and grows with every refresh.
- **Best bet**: open resorts ranked for today and tomorrow from fresh snow, forecast snow, open terrain, wind and sky.
- **Snow stakes**: snow stake webcams from OpenSnow's cam list.
- **Traffic**: GoI70's weekend I-70 forecast, with a leave-the-lot-by time per resort.
- **History**: an encyclopedia-style page per resort from `content/history.json`, with archive photographs credited and linked.
- **Snow forecast and history**: OpenSnow's 15-day history and 15-day forecast per resort.

## Refresh

```bash
./refresh.sh
```

That writes `dist/index.html`. Publish that file as `index.html` to update the shared page. A run takes about four minutes.

Needs `python3` (standard library only), `curl`, and Node with Playwright and Chromium.

## How it works

| Step | Script | What it does |
|---|---|---|
| 1 | `scripts/fetch.py` | Reads each resort's OpenSnow page for its terrain status link, resort report and snow data, then reads the resort's own status page. Pages that load status with JavaScript are rendered with `scripts/cap.js`. |
| 2 | `scripts/norm.py` | Turns six different site formats into one list of lifts and trails per resort (`data/status.json`). A resort whose page fails is skipped and listed in `data/failed.json`. |
| 3 | `scripts/build.py` | Matches trail and lift names to the geometry in `geo/`. |
| 4 | `scripts/render.py` | Draws each map and infers dotted connectors (`scripts/connect.py`) from open trails to lifts. |
| 5 | `scripts/weather.py` | Builds the snow rows. |
| 6 | `scripts/page.py` | Assembles the page. |

## Hosts the fetch step needs

opensnow.com, mtnpowder.com, v4.mtnfeed.com, www.vail.com, www.breckenridge.com, www.keystoneresort.com, www.beavercreek.com, www.skicb.com, www.arapahoebasin.com, www.aspensnowmass.com, www.coppercolorado.com, api.coppercolorado.com, www.eldora.com, api.eldora.com, skiloveland.com, skimonarch.com, www.purgatory.ski

## Known limits

- Resorts with a reader: A-Basin, the four Aspen Snowmass mountains, Beaver Creek, Breckenridge, Copper, Crested Butte, Eldora, Keystone, Loveland, Monarch, Purgatory, Steamboat, Vail, Winter Park. Wolf Creek is drawn fully open only when OpenSnow reports 100%. Telluride, Sunlight, Ski Cooper, Powderhorn, Echo, Howelsen, Hesperus and Silverton have no reader yet.
- Pass membership is hard-coded in `scripts/page.py` and `scripts/weather.py`; check it each season.
- `geo/` is a Colorado extract of OpenSkiMap (OpenStreetMap data, ODbL). It does not refresh itself.
- Resort sites change their pages. When a reader breaks, that resort drops off the terrain tab until `scripts/norm.py` is fixed.
