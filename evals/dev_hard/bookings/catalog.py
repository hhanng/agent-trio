DEFAULT_SERVICES = {
    "haircut": {"name": "Haircut", "cents": 4000, "minutes": 45},
    "color": {"name": "Color", "cents": 9500, "minutes": 90},
    "trim": {"name": "Beard Trim", "cents": 2000, "minutes": 20},
}


def get_service(code):
    if code not in DEFAULT_SERVICES:
        raise KeyError(f"Unknown service: {code}")
    return DEFAULT_SERVICES[code]
