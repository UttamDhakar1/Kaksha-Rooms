"""Core loop + safety tests against a moto DynamoDB table. Bedrock is stubbed.

Run from backend/:  ../.venv/Scripts/python -m pytest -q
"""
import json
import os
import sys
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "seed"))

os.environ.update({
    "AWS_DEFAULT_REGION": "us-east-1", "AWS_REGION": "us-east-1",
    "AWS_ACCESS_KEY_ID": "testing", "AWS_SECRET_ACCESS_KEY": "testing",
    "TABLE_NAME": "test-table", "BEDROCK_MODEL_ID": "stub-model",
})

from src.agents import bedrock  # noqa: E402
from src.handlers import doubts, insights, marks, parent, rooms, updates  # noqa: E402
from src.handlers.common import db  # noqa: E402
import seed as seed_mod  # noqa: E402

CSV = (ROOT / "seed" / "test4.csv").read_text()


def fake_converse(system, user_text, **kw):
    if "Class Insights" in system:
        return json.dumps({"summary": "Class is stuck on Friction.", "stuckTopics": [
            {"topic": "Friction", "evidence": "avg 66%, 3 doubts", "suggestion": "Board example."}]})
    if "Doubt Agent" in system:
        return "TOPIC: Friction\n\nHint: which way would it slide without friction?"
    payload = json.loads(user_text)
    return f"{payload['firstName']} draft ({payload['lang']})."


@pytest.fixture()
def room(monkeypatch):
    with mock_aws():
        boto3.client("dynamodb").create_table(
            TableName="test-table", BillingMode="PAY_PER_REQUEST",
            AttributeDefinitions=[{"AttributeName": "PK", "AttributeType": "S"},
                                  {"AttributeName": "SK", "AttributeType": "S"}],
            KeySchema=[{"AttributeName": "PK", "KeyType": "HASH"},
                       {"AttributeName": "SK", "KeyType": "RANGE"}],
        )
        db.reset_table_cache()
        monkeypatch.setattr(bedrock, "converse", fake_converse)
        seed_mod.seed()
        yield "demo-room"
        db.reset_table_cache()


def call(handler, route_key, path, body=None, qs=None):
    event = {"routeKey": route_key, "pathParameters": path, "queryStringParameters": qs,
             "headers": {"content-type": "application/json"},
             "body": json.dumps(body) if body is not None else None}
    resp = handler.handler(event, None)
    return resp["statusCode"], json.loads(resp["body"])


def upload(room_id):
    return call(marks, "POST /rooms/{roomId}/tests", {"roomId": room_id},
                {"csv": CSV, "testName": "Rotational Motion", "date": "2026-12-19"})


def feed(room_id, parent_id):
    return call(parent, "GET /rooms/{roomId}/parent/{parentId}/feed", {"roomId": room_id, "parentId": parent_id})


def test_room_and_scores(room):
    s, body = call(rooms, "GET /rooms/{roomId}", {"roomId": room})
    assert s == 200 and len(body["members"]) == 9
    s, body = call(rooms, "GET /rooms/{roomId}/students/{studentId}/scores",
                   {"roomId": room, "studentId": "student-diya"})
    assert [t["score"] for t in body["tests"]] == [27, 36, 46]


def test_upload_creates_pending_drafts_in_parent_language(room):
    s, body = upload(room)
    assert s == 201 and len(body["drafted"]) == 4 and not body["failed"]
    assert all(d["status"] == "pending" and "approvedBy" not in d for d in body["drafted"])
    langs = {d["studentId"]: d["lang"] for d in body["drafted"]}
    assert langs["student-kabir"] == "hi" and langs["student-aarav"] == "en"


def test_pending_update_never_appears_in_parent_feed(room):
    _, before = feed(room, "parent-diya")
    upload(room)
    _, after = feed(room, "parent-diya")
    assert after["items"] == before["items"] == []   # Diya had no approved update; new one is pending

    # Even a forged item with status=approved but no approvedBy must stay hidden.
    db.put_update(room, {"studentId": "student-diya", "status": "approved", "finalText": "forged",
                         "draftText": "forged"})
    _, forged = feed(room, "parent-diya")
    assert forged["items"] == []


def test_approve_shows_exactly_that_update_to_that_parent(room):
    _, up = upload(room)
    diya = next(d for d in up["drafted"] if d["studentId"] == "student-diya")
    s, _ = call(updates, "POST /rooms/{roomId}/updates/{updateId}/approve",
                {"roomId": room, "updateId": diya["updateId"]},
                {"finalText": "Edited by teacher.", "approvedBy": "teacher-meera"})
    assert s == 200
    _, f = feed(room, "parent-diya")
    assert [i["updateId"] for i in f["items"]] == [diya["updateId"]]
    assert f["items"][0]["finalText"] == "Edited by teacher." and "draftText" not in f["items"][0]
    _, other = feed(room, "parent-ishaan")
    assert other["items"] == []


def test_only_teacher_can_approve_and_only_once(room):
    _, up = upload(room)
    uid = up["drafted"][0]["updateId"]
    path = {"roomId": room, "updateId": uid}
    s, _ = call(updates, "POST /rooms/{roomId}/updates/{updateId}/approve", path,
                {"finalText": "x", "approvedBy": "parent-aarav"})
    assert s == 403
    s, _ = call(updates, "POST /rooms/{roomId}/updates/{updateId}/approve", path, {"finalText": "", "approvedBy": "teacher-meera"})
    assert s == 400
    s, _ = call(updates, "POST /rooms/{roomId}/updates/{updateId}/reject", path, {"rejectedBy": "teacher-meera"})
    assert s == 200
    s, _ = call(updates, "POST /rooms/{roomId}/updates/{updateId}/approve", path, {"finalText": "x", "approvedBy": "teacher-meera"})
    assert s == 409


def test_doubts_hint_then_solution_and_private(room):
    path = {"roomId": room}
    s, d = call(doubts, "POST /rooms/{roomId}/doubts", path, {"studentId": "student-diya", "question": "Friction direction?"})
    assert s == 200 and d["stage"] == "hint" and d["topic"] == "Friction"
    s, d2 = call(doubts, "POST /rooms/{roomId}/doubts", path,
                 {"studentId": "student-diya", "question": "Still stuck", "doubtId": d["doubtId"]})
    assert d2["stage"] == "solution" and len(d2["turns"]) == 4
    s, _ = call(doubts, "POST /rooms/{roomId}/doubts", path, {"studentId": "parent-diya", "question": "hi"})
    assert s == 403
    _, own = call(doubts, "GET /rooms/{roomId}/doubts", path, qs={"studentId": "student-diya"})
    assert all(x["studentId"] == "student-diya" for x in own["items"])
    _, f = feed(room, "parent-diya")
    assert "Friction direction?" not in json.dumps(f)


def test_insights_ai_and_fallback(room, monkeypatch):
    s, ins = call(insights, "POST /rooms/{roomId}/insights", {"roomId": room})
    assert s == 200 and ins["source"] == "ai" and ins["stuckTopics"][0]["topic"] == "Friction"
    monkeypatch.setattr(bedrock, "converse", lambda *a, **k: "not json at all")
    s, ins = call(insights, "POST /rooms/{roomId}/insights", {"roomId": room})
    assert s == 200 and ins["source"] == "fallback" and ins["stuckTopics"]
