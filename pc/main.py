import argparse
import os
import time
from datetime import datetime

endpoint = "https://futar.bkk.hu/api/query/v1/ws/otp/api/where/arrivals-and-departures-for-stop.json"
becsi_ut_stopid = "BKK_F02743"
kelenfold_stopid = "BKK_F02744"
BKK_YELLOW = "\033[38;5;220m"
RESET = "\033[0m"
BLUE = '\033[38;5;26m'

def get_route_number(stop_time, references):
    trip_id = stop_time["tripId"]
    trip = references["trips"][trip_id]

    route_id = trip["routeId"]
    route = references["routes"][route_id]

    return route["shortName"]

def get_stop_times(stop_id, api_key):
    import requests

    params = {
    "key": api_key,
    "onlyDepartures": True,
    "minutesBefore": 0,
    "minutesAfter": 60,
    "stopId": stop_id,
    }

    response = requests.get(
    url=endpoint, 
    params=params,
    timeout=15)

    response.raise_for_status()
    data = response.json()

    return {
    "stop_times": data["data"]["entry"]["stopTimes"],
    "references": data["data"]["references"]
    }

def get_departure_time(stop_time):
    if stop_time.get("predictedDepartureTime"):
        return stop_time["predictedDepartureTime"]
    
    return stop_time["departureTime"]

def create_departures(stop_data):
    departures = []
    for stop_time in stop_data["stop_times"]: 
        departure = {
            "route_number": get_route_number(stop_time=stop_time, references=stop_data["references"]),
            "departure_time": get_departure_time(stop_time),
            "terminus": stop_time["stopHeadsign"],
            "is_predicted": bool(stop_time.get("predictedDepartureTime")),
            "wheelchair_accessible": stop_time.get("wheelchairAccessible")
        }
        departures.append(departure)
    return departures

def get_next_departures(api_key):
    becsi_data = get_stop_times(becsi_ut_stopid, api_key)
    kelenfold_data = get_stop_times(kelenfold_stopid, api_key)
    current_time = time.time()

    becsi_departures = create_departures(becsi_data)
    kelenfold_departures = create_departures(kelenfold_data)
    
    all_departures = becsi_departures + kelenfold_departures
    all_departures.sort(key=lambda departure: departure["departure_time"])
    last_successful_update = datetime.now()
    return all_departures[:5], current_time, last_successful_update

def display_departures(departures, current_time, last_successful_update, *, demo=False):
    if demo:
        print("DEMO / SAMPLE DATA (not live)")
    else:
        print("\033[2J\033[H", end="")
    print(f"{BKK_YELLOW}JÁRAT   IRÁNY                           INDULÁS{RESET}")
    print(f"{BKK_YELLOW}------------------------------------------------{RESET}")
    for departure in departures:
        minutes_until_departure = round((departure["departure_time"] - current_time) / 60)

        marker_text = ""
        route_text = departure["route_number"]
        terminus_text = departure["terminus"]
        status_text = "(élő)" if departure["is_predicted"] else "(menetrendi)"
        if departure["wheelchair_accessible"] is True:
            marker_text += "A"
        if minutes_until_departure <= 0:
            departure_text = "MOST"
        else:
            departure_text = f"{minutes_until_departure} perc"

        route_text = f'{route_text:<4}'
        terminus_text = f'{terminus_text:<32}'
        departure_text = f'{departure_text:>8}'
        status_text = f'{status_text:<12}'
 
        txt = (
            f"{BKK_YELLOW}"
            f"{marker_text:<3}"
            f'{route_text}'
            f'{terminus_text}'
            f"{departure_text:>8} "
            f"{status_text}"
            f"{RESET}"
        )
        print(txt)
    print(f"{BKK_YELLOW}A - akadálymentesített{RESET}")
    print(f"{BLUE}Frissítve: {last_successful_update.strftime('%H:%M:%S')} {RESET}")

def display_error(message, last_successful_update):
    print("\033[2J\033[H", end="")
    print("BKK KIJELZŐ")
    print("------------")
    print(message)
    print("Újrapróbálkozás...")
    if last_successful_update:
        print(f'Az utolsó frissítés: {last_successful_update.strftime("%H:%M:%S")}')
    else: 
        print("Még nem történt sikeres frissítés.")

def demo_departures(now):
    samples = [
        ("1", "Kelenföld vasútállomás M", 3, True, True),
        ("1", "Bécsi út / Vörösvári út", 6, True, False),
        ("1", "Népliget M", 11, False, None),
    ]
    return [
        {
            "route_number": route,
            "terminus": terminus,
            "departure_time": now + minutes * 60,
            "is_predicted": predicted,
            "wheelchair_accessible": accessible,
        }
        for route, terminus, minutes, predicted, accessible in samples
    ]


def main():
    parser = argparse.ArgumentParser(description="Budapest tram departures in your terminal")
    parser.add_argument("--demo", action="store_true", help="Render sample data once without network access")
    args = parser.parse_args()
    if args.demo:
        now = time.time()
        display_departures(demo_departures(now), now, datetime.fromtimestamp(now), demo=True)
        return

    import requests
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))
    api_key = os.getenv("BKK_API_KEY", "").strip()
    if not api_key or api_key == "your_api_key_here":
        parser.error("Set BKK_API_KEY in .env or run with --demo.")

    last_update = None
    try:
        while True:
            try:
                departures, now, last_update = get_next_departures(api_key)
                display_departures(departures, now, last_update)
            except requests.exceptions.Timeout:
                display_error("A BKK API nem válaszolt időben.", last_update)
            except requests.exceptions.ConnectionError:
                display_error("Nincs hálózati kapcsolat.", last_update)
            except requests.exceptions.HTTPError as error:
                status = error.response.status_code if error.response is not None else "?"
                display_error(f"HTTP-hiba történt: {status}", last_update)
            except (ValueError, KeyError, TypeError):
                display_error("A BKK API válasza nem feldolgozható.", last_update)
            except requests.exceptions.RequestException:
                display_error("Nem sikerült lekérni a BKK adatokat.", last_update)
            time.sleep(15)
    except KeyboardInterrupt:
        print("\nA kijelző leállítva.")


if __name__ == "__main__":
    main()
