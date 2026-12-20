"""DynamoDB single-table access for Kaksha Rooms.

Key layout (PK = ROOM#<roomId>):
  META                          room name, subject, teacherId
  MEMBER#<userId>               role, name, childId (parents), lang (parents)
  TEST#<testId>#STUDENT#<id>    testName, date, score, maxScore, topicScores
  UPDATE#<updateId>             studentId, draftText, finalText, lang, status, approvedBy, ...
  DOUBT#<doubtId>               studentId, question, answer, topic, turns, createdAt
  ACTIVITY#<ts>#<id>            actor, actorName, action, refId
  INSIGHT#LATEST                summary, stuckTopics, generatedAt
"""
import os
import secrets
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Attr, Key

_table = None


def table():
    global _table
    if _table is None:
        _table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
    return _table


def reset_table_cache():
    """Used by tests and the seed script after changing TABLE_NAME."""
    global _table
    _table = None


# ---------- helpers ----------

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_id():
    # Time-sortable: compact timestamp + random suffix.
    return datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f") + "-" + secrets.token_hex(3)


def pk(room_id):
    return f"ROOM#{room_id}"


def to_ddb(value):
    """Convert floats to Decimal recursively (DynamoDB rejects float)."""
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: to_ddb(v) for k, v in value.items()}
    if isinstance(value, list):
        return [to_ddb(v) for v in value]
    return value


def strip_keys(item):
    return {k: v for k, v in item.items() if k not in ("PK", "SK")}


def query_prefix(room_id, prefix, newest_first=False, limit=None, **kwargs):
    params = {
        "KeyConditionExpression": Key("PK").eq(pk(room_id)) & Key("SK").begins_with(prefix),
        "ScanIndexForward": not newest_first,
        **kwargs,
    }
    items = []
    while True:
        if limit:
            params["Limit"] = limit - len(items)
        resp = table().query(**params)
        items.extend(resp.get("Items", []))
        if "LastEvaluatedKey" not in resp or (limit and len(items) >= limit):
            break
        params["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    return items


def put(room_id, sk, attrs):
    item = {"PK": pk(room_id), "SK": sk, **to_ddb(attrs)}
    table().put_item(Item=item)
    return item


# ---------- room + members ----------

def get_meta(room_id):
    resp = table().get_item(Key={"PK": pk(room_id), "SK": "META"})
    item = resp.get("Item")
    return strip_keys(item) if item else None


def list_members(room_id):
    return [strip_keys(i) for i in query_prefix(room_id, "MEMBER#")]


def get_member(room_id, user_id):
    resp = table().get_item(Key={"PK": pk(room_id), "SK": f"MEMBER#{user_id}"})
    item = resp.get("Item")
    return strip_keys(item) if item else None


# ---------- tests / scores ----------

def put_test_result(room_id, test_id, student_id, attrs):
    return put(room_id, f"TEST#{test_id}#STUDENT#{student_id}",
               {"testId": test_id, "studentId": student_id, **attrs})


def list_test_results(room_id):
    return [strip_keys(i) for i in query_prefix(room_id, "TEST#")]


def student_scores(room_id, student_id):
    rows = [r for r in list_test_results(room_id) if r.get("studentId") == student_id]
    return sorted(rows, key=lambda r: (r.get("date", ""), r.get("testId", "")))


# ---------- activity ----------

def add_activity(room_id, actor, actor_name, action, ref_id=None):
    """actor is 'agent' or 'user'."""
    ts = now_iso()
    aid = secrets.token_hex(4)
    return strip_keys(put(room_id, f"ACTIVITY#{ts}#{aid}", {
        "activityId": aid, "actor": actor, "actorName": actor_name,
        "action": action, "refId": ref_id, "createdAt": ts,
    }))


def list_activity(room_id, limit=50):
    return [strip_keys(i) for i in query_prefix(room_id, "ACTIVITY#", newest_first=True, limit=limit)]


# ---------- updates (parent updates; approval gate) ----------

def put_update(room_id, attrs):
    update_id = attrs.get("updateId") or new_id()
    return strip_keys(put(room_id, f"UPDATE#{update_id}", {**attrs, "updateId": update_id}))


def get_update(room_id, update_id):
    resp = table().get_item(Key={"PK": pk(room_id), "SK": f"UPDATE#{update_id}"})
    item = resp.get("Item")
    return strip_keys(item) if item else None


def list_updates(room_id, status=None):
    kwargs = {}
    if status:
        kwargs["FilterExpression"] = Attr("status").eq(status)
    return [strip_keys(i) for i in query_prefix(room_id, "UPDATE#", newest_first=True, **kwargs)]


def set_update_fields(room_id, update_id, fields, require_status=None):
    """Update attributes; optionally only if current status matches (raises ConditionalCheckFailed)."""
    fields = to_ddb(fields)
    names = {f"#{k}": k for k in fields}
    values = {f":{k}": v for k, v in fields.items()}
    expr = "SET " + ", ".join(f"#{k} = :{k}" for k in fields)
    cond = "attribute_exists(SK)"
    if require_status:
        names["#status"] = "status"
        values[":required"] = require_status
        cond += " AND #status = :required"
    resp = table().update_item(
        Key={"PK": pk(room_id), "SK": f"UPDATE#{update_id}"},
        UpdateExpression=expr, ConditionExpression=cond,
        ExpressionAttributeNames=names, ExpressionAttributeValues=values,
        ReturnValues="ALL_NEW",
    )
    return strip_keys(resp["Attributes"])


def approved_updates_for_student(room_id, student_id):
    """The ONLY way parent-facing code reads updates.

    Filtered in DynamoDB and re-checked in Python: status must be 'approved'
    and approvedBy must be set, or the item is never returned.
    """
    items = query_prefix(
        room_id, "UPDATE#", newest_first=True,
        FilterExpression=Attr("status").eq("approved")
        & Attr("studentId").eq(student_id)
        & Attr("approvedBy").exists(),
    )
    return [strip_keys(i) for i in items if is_parent_visible(i, student_id)]


def is_parent_visible(item, student_id):
    return (
        item.get("status") == "approved"
        and bool(item.get("approvedBy"))
        and item.get("studentId") == student_id
        and bool(item.get("finalText"))
    )


# ---------- doubts (private to student + teacher) ----------

def put_doubt(room_id, attrs):
    doubt_id = attrs.get("doubtId") or new_id()
    return strip_keys(put(room_id, f"DOUBT#{doubt_id}", {**attrs, "doubtId": doubt_id}))


def get_doubt(room_id, doubt_id):
    resp = table().get_item(Key={"PK": pk(room_id), "SK": f"DOUBT#{doubt_id}"})
    item = resp.get("Item")
    return strip_keys(item) if item else None


def list_doubts(room_id, student_id=None):
    kwargs = {}
    if student_id:
        kwargs["FilterExpression"] = Attr("studentId").eq(student_id)
    return [strip_keys(i) for i in query_prefix(room_id, "DOUBT#", newest_first=True, **kwargs)]


# ---------- insights ----------

def put_insight(room_id, attrs):
    return strip_keys(put(room_id, "INSIGHT#LATEST", attrs))


def get_insight(room_id):
    resp = table().get_item(Key={"PK": pk(room_id), "SK": "INSIGHT#LATEST"})
    item = resp.get("Item")
    return strip_keys(item) if item else None


# ---------- maintenance ----------

def delete_room(room_id):
    keys, params = [], {"KeyConditionExpression": Key("PK").eq(pk(room_id)),
                        "ProjectionExpression": "PK, SK"}
    while True:
        resp = table().query(**params)
        keys += [{"PK": i["PK"], "SK": i["SK"]} for i in resp.get("Items", [])]
        if "LastEvaluatedKey" not in resp:
            break
        params["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    with table().batch_writer() as bw:
        for k in keys:
            bw.delete_item(Key=k)
    return len(keys)
