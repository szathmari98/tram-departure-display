# Example stop IDs: the two directions of one Budapest tram stop.
# Replace them with IDs from BKK's GTFS stops.txt for your installation.
STOP_IDS = ("BKK_F02743", "BKK_F02744")

REFRESH_INTERVAL_SECONDS = 15
LOOKAHEAD_MINUTES = 30

# Budapest: +1 in winter, +2 during daylight saving time. Adjust manually.
UTC_OFFSET_HOURS = 1
