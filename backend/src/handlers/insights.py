"""Class Insights: a 'class is stuck on X' card for the teacher."""
from src.agents import insights as insights_agent
from src.handlers.common import db
from src.handlers.common.http import HttpError, path_params, route


def _regenerate(event):
    room_id = path_params(event)["roomId"]
    if not db.get_meta(room_id):
        raise HttpError(404, "room not found")
    insight, source = insights_agent.generate(db.list_test_results(room_id), db.list_doubts(room_id))
    item = db.put_insight(room_id, {**insight, "source": source, "generatedAt": db.now_iso()})
    if insight["stuckTopics"]:
        names = ", ".join(t["topic"] for t in insight["stuckTopics"])
        db.add_activity(room_id, "agent", "Insights Agent", f"Refreshed Class Insights: stuck on {names}")
    return 200, item


def _latest(event):
    room_id = path_params(event)["roomId"]
    return 200, db.get_insight(room_id) or {"summary": None, "stuckTopics": []}


handler = route({
    "POST /rooms/{roomId}/insights": _regenerate,
    "GET /rooms/{roomId}/insights": _latest,
})
