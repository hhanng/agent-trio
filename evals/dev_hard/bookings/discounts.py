from catalog import get_service


def apply_member_rate(code, percent_off):
    if not 0 <= percent_off <= 100:
        raise ValueError("percent_off must be between 0 and 100")
    service = get_service(code)
    service["cents"] = round(service["cents"] * (1 - percent_off / 100))
    return service
