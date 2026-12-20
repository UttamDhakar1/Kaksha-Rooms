"""Room meta, members and per-student scores."""
from src.handlers.common import db
from src.handlers.common.http import HttpError, path_params, route


def _get_room(event):
    room_id = path_params(event)["roomId"]
    meta = db.get_meta(room_id)
    if not meta:
        raise HttpError(404, "room not found")
    members = db.list_members(room_id)
    return 200, {"roomId": room_id, **meta, "members": members}


def _get_scores(event):
    p = path_params(event)
    member = db.get_member(p["roomId"], p["studentId"])
    if not member or member.get("role") != "student":
        raise HttpError(404, "student not found")
    rows = db.student_scores(p["roomId"], p["studentId"])
    return 200, {"studentId": p["studentId"], "name": member.get("name"), "tests": rows}


handler = route({
    "GET /rooms/{roomId}": _get_room,
    "GET /rooms/{roomId}/students/{studentId}/scores": _get_scores,
})
