
"""Retrieve and analyze live ship data."""

import json
from urllib.error import URLError
from urllib.request import urlopen


API_URL = "https://ais.openwaters.io/v1/vessels?bbox=53,6,55,9"
STATS_API_URL = "https://ais.openwaters.io/v1/stats"


def get_ships():
    """Retrieve current vessel data from the API."""

    with urlopen(API_URL, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data


def get_global_stats():
    """Retrieve and validate global Open Waters network statistics."""

    with urlopen(STATS_API_URL, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    if not isinstance(data, dict) or not isinstance(data.get("vessels"), dict):
        raise ValueError("Unexpected statistics response: missing vessels object")

    vessels = data["vessels"]
    for key in ("total", "active", "with_position"):
        if not isinstance(vessels.get(key), int) or isinstance(vessels.get(key), bool):
            raise ValueError(f"Unexpected statistics response: vessels.{key} must be an integer")

    by_kind = vessels.get("by_kind")
    if not isinstance(by_kind, dict) or any(
        not isinstance(count, int) or isinstance(count, bool)
        for count in by_kind.values()
    ):
        raise ValueError("Unexpected statistics response: vessels.by_kind must contain integer counts")

    for key in ("last_24h", "last_7d", "last_30d"):
        if key in vessels and (
            not isinstance(vessels[key], int) or isinstance(vessels[key], bool)
        ):
            raise ValueError(f"Unexpected statistics response: vessels.{key} must be an integer")

    return data


def print_global_stats(data):
    """Print global Open Waters network vessel statistics."""

    vessels: dict = data["vessels"]
    print("\nGlobal Open Waters network statistics")
    print("-" * 45)
    print(f"Total vessels in provider records: {vessels['total']}")
    print(f"Active vessels: {vessels['active']}")
    print(f"Vessels with a position: {vessels['with_position']}")
    print("Vessels by kind:")
    by_kind: dict[str, int] = vessels["by_kind"]

    for kind, count in sorted(by_kind.items()):
        print(f"  {kind}: {count}")

    print("Vessels heard in rolling windows:")
    for key in ("last_24h", "last_7d", "last_30d"):
        if key in vessels:
            print(f"  {key}: {vessels[key]}")
        else:
            print(f"  {key}: unavailable")


def count_ships(data):
    """Return the total number of ships."""

    return len(data.get("features", []))


def get_ship_type_name(ship_type):
    """Translate AIS ship type codes into readable names."""

    if ship_type is None:
        return "Not specified"

    try:
        code = int(ship_type)
    except (TypeError, ValueError):
        return "Unknown"

    ship_types = {
        20: "Wing in Ground",
        30: "Fishing",
        31: "Towing",
        32: "Towing",
        33: "Dredging",
        34: "Diving",
        35: "Military",
        36: "Sailing",
        37: "Pleasure craft",
        40: "High speed craft",
        50: "Pilot vessel",
        51: "Search and rescue",
        52: "Tug",
        53: "Port tender",
        54: "Anti-pollution",
        55: "Law enforcement",
        58: "Medical transport",
        59: "Special vessel"
    }

    if code in ship_types:
        return ship_types[code]
    elif 60 <= code <= 69:
        return "Passenger ship"
    elif 70 <= code <= 79:
        return "Cargo ship"
    elif 80 <= code <= 89:
        return "Tanker"
    elif 90 <= code <= 99:
        return "Other ship"
    elif code == 0:
        return "Not specified"
    else:
        return "Unknown"


def print_ship_names(data):
    """Print the ship names and types of all available ships."""

    for ship in data.get("features", []):
        properties = ship.get("properties", {})
        name = properties.get("name", "Unknown")
        ship_type = properties.get("type")

        ship_type_name = get_ship_type_name(ship_type)

        print(f"{name:<30}  {ship_type_name}")



def print_ship_type_statistics(data):
    """Count ships by type and display their percentage."""

    ship_counts = {}

    for ship in data.get("features", []):
        properties = ship.get("properties", {})
        ship_type = properties.get("type")

        ship_type_name = get_ship_type_name(ship_type)

        ship_counts[ship_type_name] = (
            ship_counts.get(ship_type_name, 0) + 1
        )

    total_ships = sum(ship_counts.values())

    print("\nShip type statistics")
    print("-" * 55)
    print(f"{'Ship type':<25} {'Count':>8} {'Share':>10}")
    print("-" * 55)

    for ship_type, count in sorted(
        ship_counts.items(),
        key=lambda item: item[1],
        reverse=True
    ):
        if total_ships == 0:
            print("No ships available.")
            return

        percentage = count / total_ships * 100

        print(f"{ship_type:<25} {count:>8} {percentage:>9.1f}%")

    print("-" * 55)
    print(f"{'Total ships':<25} {total_ships:>8} {'100.0':>9}%")


def get_unique_countries(data):
    """Return a set containing all unique flag codes."""

    countries = set()

    for ship in data.get("features", []):
        properties = ship.get("properties", {})
        country = properties.get("flag")

        if country:
            countries.add(country)

    return countries


def main():
    """Retrieve ship data and display the total number of ships."""

    try:
        all_data = get_ships()
    except (URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        print(f"Regional AIS evaluation unavailable: {error}")
    else:
        print("\nRegional AIS evaluation")
        print(f"Number of ships: {count_ships(all_data)}")

        print("\nShip names:")
        print_ship_names(all_data)

        print("\nShip type statistics:")
        print_ship_type_statistics(all_data)

        print("\nCountries:")
        print(get_unique_countries(all_data))

    try:
        stats = get_global_stats()
    except (URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        print(f"Global Open Waters network statistics unavailable: {error}")
    else:
        print_global_stats(stats)


if __name__ == "__main__":
    main()
