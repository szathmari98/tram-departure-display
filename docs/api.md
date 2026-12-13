# BKK FUTÁR data flow

For each stop ID, the app requests upcoming departures, resolves trip and route references, and prefers the predicted timestamp when available. It then sorts the combined results and shows up to five departures.

The Pico variant polls with a 15-second pause between attempts (plus request and rendering time). It normalizes timestamps from seconds or milliseconds, uses the API clock, drops old departures after a 30-second grace window, and parses one stop response at a time to reduce peak memory. A 30-minute look-ahead is the default, configurable in `pico/config.py`.

The board marks departures reported as accessible with `A`; on the TFT, `M` marks a scheduled rather than predicted time. `MOST` means the departure is due now. Live requests need your own [BKK OpenData key](https://opendata.bkk.hu/keys).
