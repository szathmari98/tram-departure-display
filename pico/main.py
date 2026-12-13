import gc
import network
import time
import requests

from secrets import (
    WIFI_SSID,
    WIFI_PASSWORD,
    BKK_API_KEY,
)

from config import LOOKAHEAD_MINUTES, REFRESH_INTERVAL_SECONDS, STOP_IDS
from display import draw_screen, draw_error


BKK_ENDPOINT = (
    "https://futar.bkk.hu/api/query/v1/ws/otp/"
    "api/where/arrivals-and-departures-for-stop.json"
)

WIFI_TIMEOUT_SECONDS = 20


def normalize_timestamp(timestamp):
    if timestamp > 10_000_000_000:
        return timestamp // 1000

    return timestamp


def parameter_to_text(value):
    if isinstance(value, bool):
        return "true" if value else "false"

    return str(value)


def build_url(endpoint, parameters):
    query_parts = []

    for key, value in parameters.items():
        query_parts.append(
            "{}={}".format(
                key,
                parameter_to_text(value),
            )
        )

    return endpoint + "?" + "&".join(query_parts)


def connect_to_wifi():
    wlan = network.WLAN(network.WLAN.IF_STA)
    wlan.active(True)

    if wlan.isconnected():
        return wlan

    print("Csatlakozas a Wi-Fihez...")
    wlan.connect(
        WIFI_SSID,
        WIFI_PASSWORD,
    )

    start_time = time.ticks_ms()

    while not wlan.isconnected():
        elapsed_ms = time.ticks_diff(
            time.ticks_ms(),
            start_time,
        )

        if elapsed_ms > WIFI_TIMEOUT_SECONDS * 1000:
            raise RuntimeError(
                "A Wi-Fi-csatlakozas idotullepes miatt "
                "meghiusult."
            )

        time.sleep(0.5)

    print("Sikeres Wi-Fi-kapcsolat")
    print("Pico IP-cime:", wlan.ifconfig()[0])

    return wlan


def get_stop_times(stop_id):
    parameters = {
        "key": BKK_API_KEY,
        "onlyDepartures": True,
        "minutesBefore": 0,
        "minutesAfter": LOOKAHEAD_MINUTES,
        "stopId": stop_id,
    }

    url = build_url(
        BKK_ENDPOINT,
        parameters,
    )

    response = None

    try:
        response = requests.get(
            url,
            timeout=15,
        )

        if response.status_code != 200:
            raise RuntimeError(
                "A BKK API HTTP {} valaszt adott.".format(
                    response.status_code
                )
            )

        data = response.json()

        if data.get("code") != 200:
            raise RuntimeError("Ervenytelen BKK API-valasz.")

        entry = data["data"]["entry"]

        return {
            "stop_times": entry.get(
                "stopTimes",
                [],
            ),
            "references": data["data"]["references"],
            "current_time": normalize_timestamp(
                data["currentTime"]
            ),
        }

    finally:
        if response is not None:
            response.close()


def get_departure_time(stop_time):
    timestamp = stop_time.get("predictedDepartureTime")
    if not timestamp:
        timestamp = stop_time["departureTime"]

    return normalize_timestamp(timestamp)


def get_route_number(stop_time, references):
    trip_id = stop_time["tripId"]
    trip = references["trips"][trip_id]

    route_id = trip["routeId"]
    route = references["routes"][route_id]

    return route["shortName"]


def create_departures(stop_data):
    departures = []

    for stop_time in stop_data["stop_times"]:
        departure = {
            "route_number": get_route_number(
                stop_time,
                stop_data["references"],
            ),
            "departure_time": get_departure_time(
                stop_time
            ),
            "terminus": stop_time.get(
                "stopHeadsign",
                "Ismeretlen irany",
            ),
            "is_predicted": bool(stop_time.get("predictedDepartureTime")),
            "wheelchair_accessible": stop_time.get(
                "wheelchairAccessible",
                False,
            ),
        }

        departures.append(departure)

    return departures


def get_next_departures():
    all_departures = []
    current_time = 0

    # Release each large response before asking for the next stop.
    for stop_id in STOP_IDS:
        gc.collect()
        stop_data = get_stop_times(stop_id)
        current_time = max(current_time, stop_data["current_time"])
        all_departures.extend(create_departures(stop_data))
        del stop_data

    # Még 30 másodpercig megtartjuk a listában
    # azt a járatot, amelynek elvileg éppen most
    # kellene indulnia.
    all_departures = [
        departure
        for departure in all_departures
        if departure["departure_time"]
        >= current_time - 30
    ]

    all_departures.sort(
        key=lambda departure:
        departure["departure_time"]
    )

    return all_departures[:5], current_time


def validate_configuration():
    if not STOP_IDS:
        raise RuntimeError("Adj meg legalabb egy megalloazonositot.")

    if WIFI_SSID in ("", "your_wifi_name"):
        raise RuntimeError(
            "Hianyzik a WIFI_SSID a secrets.py fajlbol."
        )

    if WIFI_PASSWORD == "your_wifi_password":
        raise RuntimeError(
            "Hianyzik a WIFI_PASSWORD a secrets.py fajlbol."
        )

    if BKK_API_KEY in ("", "your_api_key_here"):
        raise RuntimeError(
            "Hianyzik a BKK_API_KEY a secrets.py fajlbol."
        )


def main():
    validate_configuration()
    wlan = None

    while True:
        try:
            if wlan is None or not wlan.isconnected():
                wlan = connect_to_wifi()

            departures, current_time = (
                get_next_departures()
            )

            draw_screen(
                departures,
                current_time,
            )

            print(
                "Kijelzo frissitve. "
                "{} indulas megjelenitve.".format(
                    len(departures)
                )
            )

        except Exception as error:
            # HTTP errors can include the request URL and its API key.
            message = "Frissitesi hiba: {}".format(type(error).__name__)
            print(message)
            draw_error(message, REFRESH_INTERVAL_SECONDS)

        time.sleep(
            REFRESH_INTERVAL_SECONDS
        )


if __name__ == "__main__":
    main()
