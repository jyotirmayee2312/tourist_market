# merger.py
def merge_entities(entities: list[dict]) -> dict:
    final = {
        "passenger": {},
        "flight": {},
        "boarding": {},
        "payment": {}
    }

    for e in entities:
        for k in e:
            if e[k]:
                if k in ["seatNumber", "gate"]:
                    final["boarding"][k] = e[k]
                elif k in ["invoiceNumber", "amount"]:
                    final["payment"][k] = e[k]
                elif k in ["pnr", "flightNumber", "from", "to", "travelDate"]:
                    final["flight"][k] = e[k]
                elif k == "passengerName":
                    final["passenger"]["name"] = e[k]

    return final
