# DisplayBoard 

Read me to follow. For now, take a look at the config_example.yaml file. 

Using the scripts to crop SVG images:

```bash
uv run scripts/crop_svg_viewbox.py meteocons_copy meteocons_copy_cropped --target-fill 0.9
```

## PowerController UPS status

The PowerController topic also polls the DataAPI `/ups` endpoint. Each poll adds two keys to the `powercontroller` topic data that boards receive: `ups`, a list of all UPS units, and `ups_selected`, the UPS named by `TopicPowerController.UPSName` (or the first UPS if that is blank). Each UPS dict contains `name`, `timestamp`, `time`, `charge_percent`, `runtime_sec`, `runtime` (e.g. `18m`), `battery_state` and `is_healthy`. The `primary.html` board shows the selected UPS under Internet Status. If the PowerController has no `/ups` endpoint (older versions), the UPS data stays empty and the rest of the topic works as before.

## Browser caching

The board page adds a hash of `board.js` and `styles.css` to their URLs (`/static/board.js?v=...`), calculated when the app starts. A browser therefore loads the new files straight after a deployment, even if it holds an old cached copy. A new template should link to these files the same way, and should call `scheduleBrowserRefresh()` after its topic handlers.

## Stale temperature probe readings

The PowerController DataAPI reports a `LastReadingTime` for each temperature probe. If a probe's latest reading is older than `TopicPowerController.TempProbeMaxAgeHours` (2 hours by default), its `temperature` is sent to boards as `null` and the board shows `—` in place of the reading. Set `TempProbeMaxAgeHours` to 0 to always show the reading. A probe with no `LastReadingTime` is always shown.

## Heartbeat monitor

Set `HeartbeatMonitor.Enable` to `True` and give a `WebsiteURL` to have the app ping an uptime monitor such as BetterStack or Healthchecks. The main controller loop sends the ping, no more than once every `Frequency` seconds (30 by default). If a worker thread crashes fatally, the app sends a failure ping before it exits. `sc-foundation` validates the `HeartbeatMonitor` section and sends the pings. See `config_example.yaml` for the settings.

Run the tests with:

```bash
uv run pytest
```
