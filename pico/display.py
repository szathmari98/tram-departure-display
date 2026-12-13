from machine import Pin, SPI
from config import UTC_OFFSET_HOURS
import time

from ili9341 import Display, color565
from xglcd_font import XglcdFont


BLACK = color565(0, 0, 0)
WHITE = color565(255, 255, 255)
YELLOW = color565(255, 205, 0)
BLUE = color565(40, 140, 255)

TEXT_X = 4

HEADER_Y = 4
FIRST_DEPARTURE_Y = 34
DEPARTURE_ROW_STEP = 28
FOOTNOTE_Y = 179
UPDATED_Y = 211

MARKER_X = 4
ROUTE_X = 40
TERMINUS_X = 76
DEPARTURE_RIGHT_X = 292
STATUS_X = 304

MAX_DEPARTURES = 5
TERMINUS_WIDTH = 11

# Júliusban Budapest UTC+2.
# Télen ezt UTC+1-re kell módosítani.
BUDAPEST_UTC_OFFSET_SECONDS = UTC_OFFSET_HOURS * 3600


def remove_accents(text):
    replacements = {
        "á": "a",
        "é": "e",
        "í": "i",
        "ó": "o",
        "ö": "o",
        "ő": "o",
        "ú": "u",
        "ü": "u",
        "ű": "u",
        "Á": "A",
        "É": "E",
        "Í": "I",
        "Ó": "O",
        "Ö": "O",
        "Ő": "O",
        "Ú": "U",
        "Ü": "U",
        "Ű": "U",
    }

    for accented, plain in replacements.items():
        text = text.replace(accented, plain)

    return text


def format_terminus(text):
    if "Kelenföld" in text:
        return "Kelenfold"

    if "Bécsi út" in text:
        return "Becsi ut"

    if "Népliget" in text:
        return "Nepliget"

    text = remove_accents(text)
    return text[:TERMINUS_WIDTH]


def get_marker_text(departure):
    return "A" if departure.get("wheelchair_accessible") is True else ""


def format_departure_value(departure_time, current_time):
    seconds_until_departure = departure_time - current_time

    if seconds_until_departure <= 30:
        return "MOST"

    minutes_until_departure = seconds_until_departure // 60

    if minutes_until_departure < 1:
        minutes_until_departure = 1

    return str(minutes_until_departure)

def format_timestamp(timestamp):
    local_timestamp = (
        timestamp + BUDAPEST_UTC_OFFSET_SECONDS
    )

    date_parts = time.localtime(local_timestamp)

    hour = date_parts[3]
    minute = date_parts[4]
    second = date_parts[5]

    return "{:02d}:{:02d}:{:02d}".format(
        hour,
        minute,
        second,
    )


def draw_header():
    display.draw_text(
        TEXT_X,
        HEADER_Y,
        "JARAT  IRANY        INDULAS",
        font,
        YELLOW,
    )


def draw_departure_rows(departures, current_time):
    if not departures:
        display.draw_text(
            TEXT_X,
            FIRST_DEPARTURE_Y,
            "Nincs megjelenitheto jarat",
            font,
            WHITE,
        )
        return

    for index, departure in enumerate(
        departures[:MAX_DEPARTURES]
    ):
        row_y = (
            FIRST_DEPARTURE_Y
            + index * DEPARTURE_ROW_STEP
        )

        marker_text = get_marker_text(departure)

        route_text = str(
            departure.get("route_number", "?")
        )

        terminus_text = format_terminus(
            departure.get(
                "terminus",
                "Ismeretlen",
            )
        )

        departure_text = format_departure_value(
            departure["departure_time"],
            current_time,
        )

        if departure.get("is_predicted", False):
            status_text = ""
        else:
            status_text = "M"

        display.draw_text(
            MARKER_X,
            row_y,
            marker_text,
            font,
            WHITE,
        )

        display.draw_text(
            ROUTE_X,
            row_y,
            route_text,
            font,
            WHITE,
        )

        display.draw_text(
            TERMINUS_X,
            row_y,
            terminus_text,
            font,
            WHITE,
        )

        departure_x = (
            DEPARTURE_RIGHT_X
            - len(departure_text) * 12
        )

        display.draw_text(
            departure_x,
            row_y,
            departure_text,
            font,
            WHITE,
        )

        display.draw_text(
            STATUS_X,
            row_y,
            status_text,
            font,
            WHITE,
        )


def draw_footer(current_time):
    display.draw_text(
        TEXT_X,
        FOOTNOTE_Y,
        "A - akadalymentes",
        font,
        YELLOW,
    )

    updated_text = "Frissitve: {}".format(
        format_timestamp(current_time)
    )

    display.draw_text(
        TEXT_X,
        UPDATED_Y,
        updated_text,
        font,
        BLUE,
    )


def draw_screen(departures, current_time):
    display.clear(BLACK)

    draw_header()
    draw_departure_rows(
        departures,
        current_time,
    )
    draw_footer(current_time)


def split_error_text(message, width=25, max_lines=4):
    message = remove_accents(str(message))
    lines = []

    while message and len(lines) < max_lines:
        lines.append(message[:width])
        message = message[width:]

    return lines


def draw_error(message, retry_seconds):
    display.clear(BLACK)

    display.draw_text(
        TEXT_X,
        4,
        "BKK KIJELZO - HIBA",
        font,
        YELLOW,
    )

    error_lines = split_error_text(message)

    for index, line in enumerate(error_lines):
        display.draw_text(
            TEXT_X,
            40 + index * 28,
            line,
            font,
            WHITE,
        )

    retry_text = "Ujra {} mp mulva".format(
        retry_seconds
    )

    display.draw_text(
        TEXT_X,
        190,
        retry_text,
        font,
        YELLOW,
    )


spi = SPI(
    0,
    baudrate=20_000_000,
    polarity=0,
    phase=0,
    sck=Pin(18),
    mosi=Pin(19),
    miso=Pin(16),
)

display = Display(
    spi,
    cs=Pin(17),
    dc=Pin(20),
    rst=Pin(21),
    width=320,
    height=240,
    rotation=270,
)

font = XglcdFont(
    "fonts/Unispace12x24.c",
    12,
    24,
)

display.clear(BLACK)