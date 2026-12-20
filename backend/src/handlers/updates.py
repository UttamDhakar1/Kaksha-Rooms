"""Approval Queue. Nothing reaches a parent unless a teacher approves it here."""
from botocore.exceptions import ClientError

from src.agents import progress, voice
from src.handlers.common import db
from src.handlers.common.http import HttpError, json_body, path_params, query, route

STATUSES = {"pending", "approved", "rejected"}


def _require_teacher(room_id, user_id):
    member = db.get_member(room_id, user_id) if user_id else None
    if not member or member.get("role") != "teacher":
        raise HttpError(403, "only the room's teacher can do this")
    return member


def _load_pending(room_id, update_id):
    item = db.get_update(room_id, update_id)
    if not item:
        raise HttpError(404, "update not found")
    if item.get("status") != "pending":
        raise HttpError(409, f"update is already {item.get('status')}")
    return item


def _conditional(room_id, update_id, fields):
    try:
        return db.set_update_fields(room_id, update_id, fields, require_status="pending")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise HttpError(409, "update is no longer pending")
        raise


def _list(event):
    room_id = path_params(event)["roomId"]
    status = query(event).get("status")
    if status and status not in STATUSES:
        raise HttpError(400, "status must be pending, approved or rejected")
    return 200, {"items": db.list_updates(room_id, status)}


def _approve(event):
    p = path_params(event)
    body = json_body(event)
    teacher = _require_teacher(p["roomId"], body.get("approvedBy"))
    final_text = (body.get("finalText") or "").strip()
    if not final_text:
        raise HttpError(400, "finalText is required")
    item = _load_pending(p["roomId"], p["updateId"])
    edited = final_text != (item.get("draftText") or "").strip()
    updated = _conditional(p["roomId"], p["updateId"], {
        "status": "approved", "finalText": final_text, "edited": edited,
        "approvedBy": teacher["userId"], "approvedByName": teacher["name"], "approvedAt": db.now_iso(),
    })
    verb = "Edited and approved" if edited else "Approved"
    db.add_activity(p["roomId"], "user", teacher["name"],
                    f"{verb} the parent update for {item.get('studentName', item['studentId'])}", p["updateId"])

    # Optional voice note, only AFTER approval succeeded; failure never undoes the approval.
    if body.get("voiceNote"):
        key = voice.synthesize(p["roomId"], p["updateId"], final_text, updated.get("lang", "hi"))
        if key:
            updated = db.set_update_fields(p["roomId"], p["updateId"], {"audioKey": key})
            db.add_activity(p["roomId"], "agent", "Voice Agent",
                            f"Recorded a voice note for {item.get('studentName')}'s parent (Polly)", p["updateId"])
    return 200, updated


def _reject(event):
    p = path_params(event)
    body = json_body(event)
    teacher = _require_teacher(p["roomId"], body.get("rejectedBy") or body.get("approvedBy"))
    item = _load_pending(p["roomId"], p["updateId"])
    updated = _conditional(p["roomId"], p["updateId"], {
        "status": "rejected", "rejectedBy": teacher["userId"], "rejectedAt": db.now_iso(),
        "rejectReason": (body.get("reason") or "")[:300],
    })
    db.add_activity(p["roomId"], "user", teacher["name"],
                    f"Rejected the parent update for {item.get('studentName', item['studentId'])}", p["updateId"])
    return 200, updated


def _redraft(event):
    """Teacher flips EN/HI on a pending draft: the Progress Agent rewrites it in that language."""
    p = path_params(event)
    body = json_body(event)
    teacher = _require_teacher(p["roomId"], body.get("requestedBy"))
    lang = body.get("lang")
    if lang not in ("en", "hi"):
        raise HttpError(400, "lang must be en or hi")
    item = _load_pending(p["roomId"], p["updateId"])
    tests = db.student_scores(p["roomId"], item["studentId"])
    text = progress.draft_update(item.get("studentName"), lang, tests)
    updated = _conditional(p["roomId"], p["updateId"], {"draftText": text, "lang": lang})
    db.add_activity(p["roomId"], "agent", "Progress Agent",
                    f"Redrafted the update for {item.get('studentName')} in {'Hindi' if lang == 'hi' else 'English'}"
                    f" (asked by {teacher['name']})", p["updateId"])
    return 200, updated


handler = route({
    "GET /rooms/{roomId}/updates": _list,
    "POST /rooms/{roomId}/updates/{updateId}/approve": _approve,
    "POST /rooms/{roomId}/updates/{updateId}/reject": _reject,
    "POST /rooms/{roomId}/updates/{updateId}/redraft": _redraft,
})
