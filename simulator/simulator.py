import os
import random
import time

import httpx

API_URL = os.environ.get("API_URL", "http://localhost:8000")
PLANT_ID = os.environ.get("PLANT_ID", "hypoestes-sim")
INTERVAL = float(os.environ.get("SIM_INTERVAL", "10"))  # secondi reali tra due letture

DRY, WET = 1900, 900
LOCK_TICKS = 144  # 24 h con una lettura ogni 10 minuti simulati


def step(moisture: int, pump_on: bool, lock: int) -> tuple[int, bool, int]:
    lock = max(lock - 1, 0)
    if not pump_on and moisture >= DRY and lock == 0:
        pump_on, lock = True, LOCK_TICKS

    if pump_on:
        moisture -= random.randint(200, 300)
        pump_on = moisture > WET
    else:
        moisture += random.randint(4, 12)

    return max(0, min(moisture, 4095)), pump_on, lock


def main() -> None:
    api_key = os.environ["API_KEY"]
    moisture, pump_on, lock = 1800, False, 0
    with httpx.Client(base_url=API_URL, headers={"X-API-Key": api_key}, timeout=10) as client:
        while True:
            moisture, pump_on, lock = step(moisture, pump_on, lock)
            payload = {"plant_id": PLANT_ID, "moisture": moisture, "pump_on": pump_on}
            try:
                client.post("/readings", json=payload).raise_for_status()
                print(f"inviato {payload}")
            except httpx.HTTPError as exc:
                print(f"invio fallito: {exc}")
            time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
