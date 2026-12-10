
"""Test the connection to the Open Waters AIS API."""

import json
from urllib.request import urlopen


API_URL = "https://ais.openwaters.io/v1/vessels?bbox=53,6,55,9"


def get_ships():
    """Retrieve current vessel data from the API."""

    with urlopen(API_URL, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data


def main():
    """Test the API connection and display the received data."""

    all_data = get_ships()


    # Display the first vessel in detail
    first_ship = all_data["features"][0]

    print("\nFirst vessel:")
    print(json.dumps(first_ship, indent=4))


if __name__ == "__main__":
    main()
