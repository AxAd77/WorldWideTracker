# WorldWide Tracker

A Python-based application for retrieving, analyzing, and visualizing live aircraft and vessel data.

## Features

### Aircraft Tracking
- Retrieve current aircraft positions using the OpenSky Network API.
- Filter aircraft by geographic coordinates.
- Validate position data.
- Display relevant aircraft information.

### Vessel Tracking
- Retrieve regional vessel data from the Open Waters AIS API.
- Display worldwide vessel positions on an interactive map.
- Filter vessels by category:
  - Sailing vessels
  - Pleasure craft
  - All vessels
- Display vessel information in interactive map popups.
- Retrieve and display global vessel statistics.

## Technologies & Tools

- Python 3.14
- Folium
- Branca
- Leaflet.js
- OpenSky Network API
- Open Waters AIS API
- Git & GitHub
- OpenAI Codex

## Installation

Clone the repository:

```bash
git clone https://github.com/AxAd77/WorldWideTracker.git
cd WorldWideTracker
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Usage

Run the aircraft data module:

```bash
python opensky_api.py
```

Run the vessel tracking module:

```bash
python WorldWideTracker.py
```

Generate the interactive worldwide vessel map:

```bash
python world_map.py
```

The generated map is saved as `world_tracker.html` and can be opened in a web browser.

## Data Sources

- [OpenSky Network](https://opensky-network.org/)
- [Open Waters](https://openwaters.io/)

## Development

WorldWide Tracker was developed as an independent software engineering project with support from OpenAI Codex.

Codex was used as an AI-assisted development tool for code generation, debugging, testing, and iterative implementation.

The project includes Python-based API integration, data processing, automated testing, and interactive map visualization.

## Project Status

This project is under development.

## License

No license has been assigned yet.
