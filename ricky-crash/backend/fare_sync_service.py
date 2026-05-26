import requests
import threading
import time
import urllib3

# Suppress the insecure request warning spam in your terminal caused by self-signed certificates
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class FareSyncService:
    def __init__(self, base_url, driver_id, poll_interval_sec=15):
        # rstrip("/") ensures we don't accidentally get double slashes in our URLs
        self.base_url = base_url.rstrip("/")
        self.driver_id = driver_id
        self.poll_interval_sec = poll_interval_sec
        self.session = requests.Session()
        
        # Disable SSL certificate verification for this session (fixes the SSLError)
        self.session.verify = False

        self.fare_calculator = None
        self.running = False
        self.last_known_rate = None

    def attach(self, fare_calculator):
        """
        Attach FareCalculator and start syncing
        """
        self.fare_calculator = fare_calculator
        fare_calculator.ride_completed.connect(self._on_ride_completed)

        self.running = True
        threading.Thread(
            target=self._fare_rate_poll_loop,
            daemon=True
        ).start()

    # ------------------ FARE RATE SYNC ------------------

    def _fare_rate_poll_loop(self):
        """
        Poll backend for fare rate updates
        """
        while self.running:
            try:
                # Clean URL construction
                url = f"{self.base_url}/api/fare/get"
                
                # Fetch data (verify=False is handled by self.session automatically now)
                response = self.session.get(url, timeout=5)

                if response.status_code == 200:
                    data = response.json()
                    new_rate = float(data.get("fare_rate", 0.0))

                    if self.last_known_rate != new_rate and new_rate > 0:
                        self.last_known_rate = new_rate
                        self.fare_calculator.set_fare_rate(new_rate)
                        print(f"🔄 Fare rate synced from backend: ₹{new_rate}/km")

                else:
                    print(f"⚠️ Fare rate fetch failed: HTTP {response.status_code}")

            except requests.exceptions.RequestException as e:
                print(f"❌ Fare rate sync connection error: {e}")
            except Exception as e:
                print(f"❌ Fare rate sync parsing error: {e}")

            time.sleep(self.poll_interval_sec)

    # ------------------ RIDE SYNC ------------------

    def _on_ride_completed(self, passenger_id, ride_data):
        threading.Thread(
            target=self._send_to_backend,
            args=(passenger_id, ride_data),
            daemon=True
        ).start()

    def _send_to_backend(self, passenger_id, ride_data):
        try:
            # ---------------- RIDE TYPE LOGIC ----------------
            if passenger_id == -1:
                # Private ride
                passenger_id_value = None
                ride_type = "PRIVATE"
            else:
                # Shared ride - FIXED: Converted to Integer instead of String
                passenger_id_value = int(passenger_id + 1)
                ride_type = "SHARED"

            # ---------- INDOOR TESTING GPS FALLBACK ----------
            # FIXED: If GPS hasn't locked yet, use 0.0 so the backend doesn't drop the data
            start_loc = ride_data.get("start_location") or (0.0, 0.0)
            end_loc = ride_data.get("end_location") or (0.0, 0.0)

            payload = {
                "rideId": ride_data["ride_id"],
                "driverId": self.driver_id,      # camelCase to match API standards
                "driver_id": self.driver_id,     # Kept for backward compatibility
                "rideType": ride_type,
                "passengerId": passenger_id_value,

                "startTime": ride_data["start_time"].isoformat(),
                "endTime": ride_data["end_time"].isoformat(),

                "startLatitude": start_loc[0],
                "startLongitude": start_loc[1],
                "endLatitude": end_loc[0],
                "endLongitude": end_loc[1],

                "distanceKm": ride_data["total_distance_km"],
                "fareAmount": ride_data["fare_amount"],
                "fareRate": ride_data["fare_rate_per_km"]
            }

            url = f"{self.base_url}/api/fares/autometer"

            response = self.session.post(url, json=payload, timeout=5)

            if response.status_code in [200, 201]:
                print(f"✅ {ride_type} Ride successfully synced to backend")
            else:
                print(f"⚠️ Fare sync failed: HTTP {response.status_code} - {response.text}")

        except Exception as e:
            print(f"❌ Ride backend sync error: {e}")
