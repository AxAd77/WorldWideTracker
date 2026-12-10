
"""Display worldwide AIS vessel positions on an interactive map."""

import folium
from folium.plugins import VectorGridProtobuf
from branca.element import MacroElement, Template


class VesselPopups(MacroElement):
    """Add clickable information popups to AIS vessel markers."""

    def __init__(self, layer_name, map_name):
        super().__init__()

        self.layer_name = layer_name
        self.map_name = map_name

        self._template = Template("""
        {% macro script(this, kwargs) %}

        var vesselLayer = {{ this.layer_name }};
        var vesselMap = {{ this.map_name }};

        // VectorGrid 1.3.0 point symbolizers inherit CircleMarker.getLatLng(),
        // but their position is stored as a tile pixel point. Make Leaflet
        // treat clicks as pointer clicks instead of marker clicks.
        var originalCreateVesselLayer = vesselLayer._createLayer;
        vesselLayer._createLayer = function(feature) {
            var featureLayer = originalCreateVesselLayer.apply(this, arguments);
            if (feature && feature.type === 1 && featureLayer) {
                featureLayer.getLatLng = null;
            }
            return featureLayer;
        };
        console.info("[AIS diagnosis] Leaflet version", L.version);
        console.info("[AIS diagnosis] VectorGrid point compatibility patch installed", true);

        vesselMap.getContainer().addEventListener("click", function(event) {
            console.info("[AIS diagnosis] DOM click captured", {
                target: event.target,
                clientX: event.clientX,
                clientY: event.clientY
            });
        }, true);

        var vesselFilterMode = "all";

        function matchesVesselFilter(featureLayer) {
            var properties = featureLayer.properties || {};
            var typeCode = Number(properties.type);

            if (properties.kind !== "vessel") {
                return false;
            }

            if (vesselFilterMode === "sailing") {
                return typeCode === 36;
            }
            if (vesselFilterMode === "pleasure") {
                return typeCode === 37;
            }
            if (vesselFilterMode === "both") {
                return typeCode === 36 || typeCode === 37;
            }

            // The default "all" mode keeps vessels with known or unknown type codes.
            return true;
        }

        function applyVesselFilter() {
            var targets = vesselMap._targets || {};

            Object.keys(targets).forEach(function(targetId) {
                var featureLayer = targets[targetId];
                if (!featureLayer || !featureLayer.properties || !featureLayer._path || !featureLayer._path.style) {
                    return;
                }

                featureLayer._path.style.display = matchesVesselFilter(featureLayer) ? "" : "none";
            });
        }

        vesselLayer.on("tileload", applyVesselFilter);

        var vesselFilterControl = L.control({position: "bottomleft"});
        vesselFilterControl.onAdd = function() {
            var container = L.DomUtil.create("div", "leaflet-control");
            container.style.background = "white";
            container.style.padding = "8px";
            container.style.borderRadius = "4px";
            container.style.boxShadow = "0 1px 5px rgba(0,0,0,0.4)";

            var label = L.DomUtil.create("label", "", container);
            label.htmlFor = "vessel-category-filter";
            label.textContent = "Vessel filter ";

            var select = L.DomUtil.create("select", "", container);
            select.id = "vessel-category-filter";
            select.setAttribute("aria-label", "Filter vessel categories");
            select.innerHTML =
                '<option value="all">All vessels</option>' +
                '<option value="sailing">Sailing vessels (36)</option>' +
                '<option value="pleasure">Pleasure craft (37)</option>' +
                '<option value="both">Both yacht categories (36 + 37)</option>';
            select.value = vesselFilterMode;
            select.addEventListener("change", function() {
                vesselFilterMode = select.value;
                applyVesselFilter();
            });

            L.DomEvent.disableClickPropagation(container);
            L.DomEvent.disableScrollPropagation(container);
            return container;
        };
        vesselFilterControl.addTo(vesselMap);
        applyVesselFilter();

        function shipTypeName(code) {
            if (code === undefined || code === null) {
                return "Not specified";
            }

            code = Number(code);

            const types = {
                20: "Wing in Ground",
                30: "Fishing",
                31: "Towing",
                32: "Towing",
                33: "Dredging",
                34: "Diving",
                35: "Military",
                36: "Sailing",
                37: "Pleasure craft",
                50: "Pilot vessel",
                51: "Search and rescue",
                52: "Tug",
                53: "Port tender",
                54: "Anti-pollution",
                55: "Law enforcement",
                58: "Medical transport"
            };

            if (types[code]) {
                return types[code];
            } else if (code >= 40 && code <= 49) {
                return "High speed craft";
            } else if (code >= 60 && code <= 69) {
                return "Passenger ship";
            } else if (code >= 70 && code <= 79) {
                return "Cargo ship";
            } else if (code >= 80 && code <= 89) {
                return "Tanker";
            } else if (code >= 90 && code <= 99) {
                return "Other ship";
            } else if (code === 0) {
                return "Not specified";
            }

            return "Unknown";
        }

        function safeValue(value) {
            if (value === undefined || value === null || value === "") {
                return "Not available";
            }

            return String(value);
        }

        function escapeHtml(value) {
            return safeValue(value).replace(/[&<>"']/g, function(char) {
                return {
                    "&": "&amp;",
                    "<": "&lt;",
                    ">": "&gt;",
                    '"': "&quot;",
                    "'": "&#039;"
                }[char];
            });
        }

        function getVesselProperties(event) {
            return event.layer && event.layer.properties ? event.layer.properties : null;
        }

        function isValidLatLng(latlng) {
            return latlng !== undefined && latlng !== null &&
                Number.isFinite(latlng.lat) && Number.isFinite(latlng.lng) &&
                latlng.lat >= -90 && latlng.lat <= 90 &&
                latlng.lng >= -180 && latlng.lng <= 180;
        }

vesselLayer.on("click", function(event) {

    console.info("[AIS diagnosis] VectorGrid click event", event);
    console.info("[AIS diagnosis] event.latlng", event.latlng);
    console.info("[AIS diagnosis] event.layer", event.layer);
    console.info("[AIS diagnosis] event.layer.getLatLng", event.layer && event.layer.getLatLng);
    console.info("[AIS diagnosis] event.layer.properties", event.layer && event.layer.properties);
    console.info("[AIS diagnosis] event.propagatedFrom", event.propagatedFrom);

    var properties = getVesselProperties(event);

    if (!properties) {
        console.warn("Vessel click had no feature properties.", event);
        return;
    }

    var latlng = event.latlng;

    if (!isValidLatLng(latlng)) {
        console.warn("[AIS diagnosis] VectorGrid event has no valid event.latlng.", latlng);
        return;
    }

    var popupContent = `
        <div style="min-width: 200px;">
            <h3>${escapeHtml(properties.name || "Unknown")}</h3>
            <b>MMSI:</b> ${escapeHtml(properties.mmsi)}<br>
            <b>Kind:</b> ${escapeHtml(properties.kind)}<br>
            <b>Ship type:</b> ${escapeHtml(shipTypeName(properties.type))}<br>
            <b>Type code:</b> ${escapeHtml(properties.type)}<br>
            <b>Flag:</b> ${escapeHtml(properties.flag)}<br>
            <b>AIS class:</b> ${escapeHtml(properties.class)}<br>
            <b>Speed:</b> ${escapeHtml(properties.sog)} knots<br>
            <b>Course:</b> ${escapeHtml(properties.cog)}°<br>
            <b>Heading:</b> ${escapeHtml(properties.heading !== undefined ? properties.heading : properties.hdg)}°<br>
            <b>Position age:</b> ${escapeHtml(properties.age_s)} seconds<br>
            <b>Source:</b> ${escapeHtml(properties.source)}<br>
            <b>Receiver:</b> ${escapeHtml(properties.station)}
        </div>
    `;

    L.popup()
        .setLatLng(latlng)
        .setContent(popupContent)
        .openOn(vesselMap);
});

        vesselMap.attributionControl.addAttribution(
            'AIS data &copy; <a href="https://openwaters.io/ais/" target="_blank" rel="noopener">Open Waters</a>'
        );
        setInterval(function() {
            if (!document.hidden && vesselMap.hasLayer(vesselLayer)) {
                vesselLayer.redraw();
            }
        }, 15000);


        {% endmacro %}
        """)


def draw_world_map():
    """Create and save a worldwide AIS vessel map."""

    world_map = folium.Map(
        location=[20, 0],
        zoom_start=2,
        tiles="OpenStreetMap"
    )

    tile_url = (
        "https://ais.openwaters.io/v1/vessels/tiles/"
        "{z}/{x}/{y}"
    )

    styles = {
        "vessels": {
            "radius": 4,
            "fill": True,
            "fillColor": "#1565c0",
            "color": "#ffffff",
            "weight": 1,
            "fillOpacity": 0.8
        }
    }

    vessel_layer = VectorGridProtobuf(
        tile_url,
        "AIS vessels",
        {
            "vectorTileLayerStyles": styles,
            "interactive": True,
            "fetchOptions": {"cache": "no-cache"}
        }
    )

    vessel_layer.add_to(world_map)

    world_map.add_child(
        VesselPopups(
            vessel_layer.get_name(),
            world_map.get_name()
        )
    )

    folium.LayerControl().add_to(world_map)

    world_map.save("world_tracker.html")

    print("World map saved as world_tracker.html")


if __name__ == "__main__":
    draw_world_map()
