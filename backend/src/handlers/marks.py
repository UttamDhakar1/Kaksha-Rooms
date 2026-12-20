"""POST /rooms/{roomId}/tests — upload marks CSV, then the Progress Agent drafts parent updates.

Body (JSON):  {"csv": "studentId,topic,score,maxScore\n...", "testName": "Rotational Motion",
               "date": "2026-12-19", "testId": "optional", "lang": "optional en|hi override"}
Or a raw CSV body with ?testName=&date= query params.
"""
import csv
import io
import re
from datetime import date as date_cls

from src.agents import progress
from src.handlers.common import db
from src.handlers.common.http import HttpError, json_body, path_params, query, raw_body, route

REQUIRED_COLS = {"studentId", "topic", "score", "maxScore"}


def parse_csv(text):
    reader = csv.DictReader(io.StringIO(text.strip().lstrip("\ufeff")))
    cols = {c.strip() for c in (reader.fieldnames or [])}
    if not REQUIRED_COLS <= cols:
        raise HttpError(400, f"CSV needs columns: {', '.join(sorted(REQUIRED_COLS))}")
    per_student = {}
    for n, row in enumerate(reader, start=2):
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        if not row.get("studentId"):
            continue
        try:
            score, max_score = float(row["score"]), float(row["maxScore"])
        except ValueError:
            raise HttpError(400, f"line {n}: score and maxScore must be numbers")
        if max_score <= 0 or score < 0 or score > max_score:
            raise HttpError(400, f"line {n}: score must be between 0 and maxScore")
        topics = per_student.setdefault(row["studentId"], {})
        topics[row["topic"] or "General"] = {"score": _num(score), "maxScore": _num(max_score)}
    if not per_student:
        raise HttpError(400, "CSV has no rows")
    return per_student


def _num(x):
    return int(x) if float(x).is_integer() else round(x, 2)


def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "test"


def _upload(event):
    room_id = path_params(event)["roomId"]
    meta = db.get_meta(room_id)
    if not meta:
        raise HttpError(404, "room not found")

    ctype = (event.get("headers") or {}).get("content-type", "")
    if "json" in ctype or (event.get("body") or "").lstrip().startswith("{"):
        body = json_body(event)
        csv_text = body.get("csv", "")
    else:
        body = dict(query(event))
        csv_text = raw_body(event)
    test_name = (body.get("testName") or "").strip() or "Test"
    test_date = (body.get("date") or "").strip() or date_cls.today().isoformat()
    test_id = body.get("testId") or f"{test_date}-{_slug(test_name)}"
    lang_override = body.get("lang") if body.get("lang") in ("en", "hi") else None

    per_student = parse_csv(csv_text)
    members = {m["userId"]: m for m in db.list_members(room_id)}
    unknown = [s for s in per_student if members.get(s, {}).get("role") != "student"]
    if unknown:
        raise HttpError(400, f"unknown studentId(s): {', '.join(unknown)}")
    parent_lang = {m["childId"]: m.get("lang", "en") for m in members.values()
                   if m.get("role") == "parent" and m.get("childId")}
    teacher = members.get(meta.get("teacherId"), {})

    for sid, topics in per_student.items():
        db.put_test_result(room_id, test_id, sid, {
            "testName": test_name, "date": test_date,
            "score": _num(sum(t["score"] for t in topics.values())),
            "maxScore": _num(sum(t["maxScore"] for t in topics.values())),
            "topicScores": topics,
        })
    db.add_activity(room_id, "user", teacher.get("name", "Teacher"),
                    f"Uploaded marks for {test_name} ({len(per_student)} students)", test_id)

    # Progress Agent: one draft per student, run in parallel to stay inside the API timeout.
    all_results = db.list_test_results(room_id)
    jobs = []
    for sid in per_student:
        tests = sorted((r for r in all_results if r["studentId"] == sid),
                       key=lambda r: (r.get("date", ""), r.get("testId", "")))
        jobs.append({"studentId": sid, "name": members[sid]["name"],
                     "lang": lang_override or parent_lang.get(sid, "en"), "tests": tests})

    drafted, failed = [], []
    for job, text, err in progress.draft_many(jobs):
        if text:
            drafted.append(db.put_update(room_id, {
                "studentId": job["studentId"], "studentName": job["name"],
                "testId": test_id, "testName": test_name, "lang": job["lang"],
                "draftText": text, "status": "pending", "agent": "Progress Agent",
                "createdAt": db.now_iso(),
            }))
        else:
            failed.append({"studentId": job["studentId"], "error": err})

    if drafted:
        db.add_activity(room_id, "agent", "Progress Agent",
                        f"Drafted {len(drafted)} parent updates · pending approval", test_id)
    if failed:
        db.add_activity(room_id, "agent", "Progress Agent",
                        f"Could not draft {len(failed)} updates (will need a retry)", test_id)

    return 201, {"testId": test_id, "testName": test_name, "students": len(per_student),
                 "drafted": drafted, "failed": failed}


handler = route({"POST /rooms/{roomId}/tests": _upload})
