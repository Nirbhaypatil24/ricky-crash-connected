import threading
import requests
import urllib3

# Suppress the insecure request warning spam in your terminal
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class SosSyncService:
    def __init__(self, base_url=None, driver_id="DRIVER-1"):
        # FIXED: Updated to your current active EC2 backend link
        self.base_url = (
            base_url
            or "https://ec2-3-109-49-80.ap-south-1.compute.amazonaws.com/api/sos"
        ).rstrip("/")
        self.driver_id = driver_id
        
        self.session = requests.Session()
        self.session.verify = False # Bypass SSL for self-signed certs
        
        print(f"🔗 SosSyncService initialized with backend URL: {self.base_url}")

    def attach(self, sos_system):
        sos_system.sos_activated.connect(self._on_sos_activated)
        print("✅ SosSyncService attached to SOSSystem signals")

    def _on_sos_activated(self, sos_data):
        threading.Thread(
            target=self._send_to_backend,
            args=(sos_data,),
            daemon=True
        ).start()

    def _send_to_backend(self, sos_data):
        try:
            location = sos_data.get("location")

            # Defensive indoor fallback to prevent 0.0, 0.0 ocean dots
            if location and location != (0.0, 0.0):
                lat = float(location[0])
                lon = float(location[1])
            else:
                lat = 19.8758 
                lon = 75.3393 

            payload = {
                "driverId": self.driver_id,
                "type": sos_data.get("type", "SOS_BUTTON"),
                "latitude": lat,
                "longitude": lon,
                "status": "ACTIVE",
                "timestamp": sos_data.get("timestamp")
            }

            response = self.session.post(
                self.base_url,
                json=payload,
                timeout=5
            )

            if response.status_code in (200, 201):
                print(f"✅ SOS synced successfully to backend: {response.text}")
            else:
                print(f"⚠️ SOS sync failed [{response.status_code}]: {response.text}")

        except Exception as e:
            print(f"❌ SOS backend sync error: {e}")
