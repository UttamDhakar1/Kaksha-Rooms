"""Room activity feed: every agent and human action, newest first."""
from src.handlers.common import db
from src.handlers.common.http import HttpError, path_params, query, route


def _list(event):
    room_id = path_params(event)["roomId"]
    try:
        limit = max(1, min(int(query(event).get("limit", 50)), 200))
    except ValueError:
        raise HttpError(400, "limit must be a number")
    return 200, {"items": db.list_activity(room_id, limit=limit)}


handler = route({"GET /rooms/{roomId}/activity": _list})
