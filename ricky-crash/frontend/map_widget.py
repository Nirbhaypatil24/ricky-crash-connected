"""
Live GPS Map Widget using Leaflet & OpenStreetMap
Updated: Added Raspberry Pi Anti-Crash Flags
"""

import os

# --- FIX: Prevent Raspberry Pi QtWebEngine Black Screen / Segfaults ---
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--no-sandbox --disable-gpu"
os.environ["QTWEBENGINE_DISABLE_SANDBOX"] = "1"

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt5.QtCore import pyqtSignal, Qt

try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    WEB_ENGINE_AVAILABLE = True
except ImportError:
    WEB_ENGINE_AVAILABLE = False

class MapWidget(QWidget):
    location_resolved = pyqtSignal(str) 

    def __init__(self):
        super().__init__()
        self.current_lat = 19.4758 
        self.current_lon = 75.3800
        self.setup_ui()

    def setup_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        if WEB_ENGINE_AVAILABLE:
            self.view = QWebEngineView()
            self.layout.addWidget(self.view)
            self.init_map()
        else:
            self.view = None
            self.error_label = QLabel(
                "⚠️ PyQtWebEngine is missing.\n\n"
                "Run this in terminal:\n"
                "sudo apt install python3-pyqt5.qtwebengine"
            )
            self.error_label.setAlignment(Qt.AlignCenter)
            self.error_label.setStyleSheet("color: #FF3B30; font-size: 18px; background: #1C1C1E;")
            self.layout.addWidget(self.error_label)

    def init_map(self):
        html_content = """
        <!DOCTYPE html>
        <html>
        <head>
            <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" />
            <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
            <style> 
                body, html, #map { height: 100%; margin: 0; padding: 0; background: #1C1C1E; } 
                .leaflet-control-attribution { display: none !important; }
            </style>
        </head>
        <body>
            <div id="map"></div>
            <script>
                var map = L.map('map', {zoomControl: false}).setView([19.4758, 75.3800], 16);
                
                L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
                    maxZoom: 19
                }).addTo(map);
                
                var markerIcon = L.divIcon({
                    className: 'custom-div-icon',
                    html: "<div style='background-color:#FF3B30; height:16px; width:16px; border-radius:50%; border:3px solid white; box-shadow: 0 0 10px rgba(0,0,0,0.5);'></div>",
                    iconSize: [22, 22],
                    iconAnchor: [11, 11]
                });
                
                var marker = L.marker([19.4758, 75.3800], {icon: markerIcon}).addTo(map);

                function updateLocation(lat, lng) {
                    var newPos = new L.LatLng(lat, lng);
                    marker.setLatLng(newPos);
                    map.panTo(newPos, {animate: true, duration: 1.0}); 
                }
            </script>
        </body>
        </html>
        """
        self.view.setHtml(html_content)

    def update_gps_location(self, lat, lon):
        if lat == 0.0 and lon == 0.0:
            return 
            
        self.current_lat = lat
        self.current_lon = lon
        
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view'):
            js_code = f"updateLocation({lat}, {lon});"
            self.view.page().runJavaScript(js_code)
            
        self.location_resolved.emit(f"LAT: {lat:.5f} | LON: {lon:.5f}")
