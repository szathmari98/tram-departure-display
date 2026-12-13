# Budapest Tram Departure Display

A tabletop departure board for Budapest trams. It merges departures from two stop IDs, shows the line and destination, and distinguishes live predictions from scheduled times. The display is in Hungarian.

| Version | What it does |
| --- | --- |
| [Pico firmware](pico/) | Runs on a Raspberry Pi Pico 2 WH with a 2.8-inch ILI9341 SPI display. |
| [PC prototype](pc/) | Renders the departure board in a terminal, with an offline demo. |

## See the PC demo

From the repository root, with Python 3.10+:

```sh
python pc/main.py --demo
```

No hardware, credentials, extra packages, or network access required.

```text
DEMO / SAMPLE DATA (not live)
JÁRAT   IRÁNY                           INDULÁS
------------------------------------------------
A  1   Kelenföld vasútállomás M          3 perc (élő)
   1   Bécsi út / Vörösvári út           6 perc (élő)
   1   Népliget M                       11 perc (menetrendi)
```

For live terminal mode, install `pc/requirements.txt`, copy `pc/.env.example` to `pc/.env`, set your [BKK OpenData API key](https://opendata.bkk.hu/keys), and run `python pc/main.py`.

## Pico setup

1. Install [MicroPython for Pico 2 W](https://micropython.org/download/RPI_PICO2_W/) and the `requests` package from [micropython-lib](https://github.com/micropython/micropython-lib/tree/master/python-ecosys/requests).
2. Connect the TFT using the [signal wiring notes](docs/hardware.md).
3. Copy `pico/main.py`, `pico/display.py` and `pico/config.py` to the Pico filesystem root. Provide `ili9341.py`, `xglcd_font.py` and `fonts/Unispace12x24.c` from the [upstream driver project](https://github.com/rdagger/micropython-ili9341). Third-party files are not included here.
4. Copy `pico/secrets.example.py` to `secrets.py` on the Pico and enter your Wi-Fi details and API key. Don't commit this file.
5. Set your stop IDs and local UTC offset in `config.py` and reboot the Pico. The bundled IDs are examples from the original setup; look up other stops in the BKK GTFS `stops.txt`.

See the [API data flow](docs/api.md). Run `python -m unittest discover -s tests` for the PC sample-data checks.
