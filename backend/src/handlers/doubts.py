"""Doubts: private to the student who asked and the teacher. No parent route reads these."""
from src.agents import doubt as doubt_agent
from src.handlers.common import db
from src.handlers.common.http import HttpError, json_body, path_params, query, route


def _room_topics(room_id):
    topics = []
    for r in db.list_test_results(room_id):
        for t in (r.get("topicScores") or {}):
            if t not in topics:
                topics.append(t)
    return topics or None


def _ask(event):
    room_id = path_params(event)["roomId"]
    body = json_body(event)
    student_id = body.get("studentId")
    question = (body.get("question") or "").strip()
    member = db.get_member(room_id, student_id) if student_id else None
    if not member or member.get("role") != "student":
        raise HttpError(403, "only students in this room can ask doubts")
    if not question:
        raise HttpError(400, "question is required")
    if len(question) > 2000:
        raise HttpError(400, "question is too long")

    existing = None
    if body.get("doubtId"):
        existing = db.get_doubt(room_id, body["doubtId"])
        if not existing or existing.get("studentId") != student_id:
            raise HttpError(404, "doubt not found")

    turns = list(existing["turns"]) if existing else []
    turns.append({"role": "student", "text": question})
    topic, reply, stage = doubt_agent.answer(turns, _room_topics(room_id))
    if existing:
        topic = existing.get("topic") or topic
    turns.append({"role": "agent", "text": reply, "stage": stage, "topic": topic})

    item = db.put_doubt(room_id, {
        "doubtId": existing["doubtId"] if existing else None,
        "studentId": student_id, "studentName": member["name"],
        "question": existing["question"] if existing else question,
        "answer": reply, "topic": topic, "stage": stage, "turns": turns,
        "createdAt": existing["createdAt"] if existing else db.now_iso(),
        "updatedAt": db.now_iso(),
    })
    what = "a follow-up" if existing else "a doubt"
    db.add_activity(room_id, "agent", "Doubt Agent", f"Answered {what} in {topic}", item["doubtId"])
    return 200, item


def _list(event):
    room_id = path_params(event)["roomId"]
    student_id = query(event).get("studentId")
    # No studentId = teacher view (all doubts). With studentId = that student's own doubts.
    return 200, {"items": db.list_doubts(room_id, student_id)}


handler = route({
    "POST /rooms/{roomId}/doubts": _ask,
    "GET /rooms/{roomId}/doubts": _list,
})
