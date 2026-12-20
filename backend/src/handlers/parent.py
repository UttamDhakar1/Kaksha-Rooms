"""Parent feed. Returns ONLY teacher-approved updates for the parent's own child.

This handler deliberately never touches doubts, practice attempts or draft text.
"""
from src.agents import voice
from src.handlers.common import db
from src.handlers.common.http import HttpError, path_params, route

# Whitelist of fields a parent may see. draftText, rejectReason etc. never leave the server.
PARENT_FIELDS = ("updateId", "studentId", "studentName", "testId", "testName", "lang",
                 "finalText", "approvedBy", "approvedByName", "approvedAt", "audioKey", "audioUrl")


def _feed(event):
    p = path_params(event)
    parent = db.get_member(p["roomId"], p["parentId"])
    if not parent or parent.get("role") != "parent" or not parent.get("childId"):
        raise HttpError(404, "parent not found")
    child = db.get_member(p["roomId"], parent["childId"]) or {}
    items = db.approved_updates_for_student(p["roomId"], parent["childId"])
    feed = [{k: i[k] for k in PARENT_FIELDS if k in i} for i in items]
    for f in feed:
        if f.get("audioKey"):
            f["audioUrl"] = voice.presign(f.pop("audioKey"))
    return 200, {
        "parent": {"userId": parent["userId"], "name": parent.get("name"), "lang": parent.get("lang")},
        "child": {"userId": parent["childId"], "name": child.get("name")},
        "items": feed,
    }


handler = route({"GET /rooms/{roomId}/parent/{parentId}/feed": _feed})
