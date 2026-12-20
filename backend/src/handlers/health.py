from src.handlers.common.http import route


def _health(event):
    return 200, {"ok": True}


handler = route({"GET /health": _health})
