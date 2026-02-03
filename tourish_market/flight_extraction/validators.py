# validators.py

def validate_same_flight(base: dict, new: dict):
    keys = ["pnr", "flightNumber"]

    for k in keys:
        if base.get(k) and new.get(k):
            if base[k] != new[k]:
                raise ValueError("Documents belong to different flights")
                
def get_flight_key(data: dict) -> tuple:
    """
    Unique identifier for a flight
    """
    return (
        data.get("pnr", "").strip(),
        data.get("flightNumber", "").strip()
    )
