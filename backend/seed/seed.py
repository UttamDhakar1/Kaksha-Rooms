"""Seed (or reset) the synthetic demo room.

All names and data here are made up. Running it again wipes the room and rewrites it,
so it doubles as the demo reset.

Usage (from backend/):
  python seed/seed.py                      # table from stack 'kaksha-rooms' outputs
  python seed/seed.py --table MyTable
  TABLE_NAME=MyTable python seed/seed.py
"""
import argparse
import os
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.handlers.common import db  # noqa: E402

ROOM_ID = "demo-room"
TEACHER = {"userId": "teacher-meera", "role": "teacher", "name": "Meera Iyer"}

STUDENTS = [
    # pattern is only a seed label; it is never shown to parents.
    {"userId": "student-aarav", "role": "student", "name": "Aarav Mehta", "pattern": "steady"},
    {"userId": "student-diya", "role": "student", "name": "Diya Nair", "pattern": "improving"},
    {"userId": "student-kabir", "role": "student", "name": "Kabir Singh", "pattern": "slipping"},
    {"userId": "student-ishaan", "role": "student", "name": "Ishaan Rao", "pattern": "careless-but-strong"},
]

PARENTS = [
    {"userId": "parent-aarav", "role": "parent", "name": "Rakesh Mehta", "childId": "student-aarav", "lang": "en"},
    {"userId": "parent-diya", "role": "parent", "name": "Lakshmi Nair", "childId": "student-diya", "lang": "en"},
    {"userId": "parent-kabir", "role": "parent", "name": "Gurpreet Singh", "childId": "student-kabir", "lang": "hi"},
    {"userId": "parent-ishaan", "role": "parent", "name": "Sunita Rao", "childId": "student-ishaan", "lang": "hi"},
]

TESTS = [
    {"testId": "t1-kinematics", "testName": "Kinematics", "date": "2026-11-08",
     "topics": ["1D motion", "Projectile motion", "Relative motion"]},
    {"testId": "t2-laws-of-motion", "testName": "Laws of Motion", "date": "2026-11-22",
     "topics": ["Free-body diagrams", "Friction", "Circular motion"]},
    {"testId": "t3-work-energy", "testName": "Work-Energy", "date": "2026-12-06",
     "topics": ["Work-energy theorem", "Conservation of energy", "Power & collisions"]},
]
TOPIC_MAX = 20

# Per-topic scores out of 20, one list per test, in TESTS order.
SCORES = {
    "student-aarav":  [[15, 14, 13], [14, 13, 15], [15, 14, 14]],   # steady ~70%
    "student-diya":   [[10, 8, 9],   [13, 11, 12], [16, 15, 15]],   # improving 45 -> 77%
    "student-kabir":  [[18, 17, 16], [15, 12, 13], [12, 10, 9]],    # slipping 85 -> 52%
    "student-ishaan": [[19, 12, 18], [11, 17, 18], [18, 19, 11]],   # strong, drops easy marks
}

# Previously approved parent updates (from the Work-Energy test), so the parent view isn't empty.
APPROVED = [
    {"studentId": "student-aarav", "parentLang": "en", "testId": "t3-work-energy", "testName": "Work-Energy",
     "createdAt": "2026-12-07T10:15:00.000000Z", "approvedAt": "2026-12-07T18:40:00.000000Z",
     "text": ("Aarav scored 43/60 in the Work-Energy test, steady with his last two tests.\n"
              "Strength: he applies the work-energy theorem cleanly and shows his steps.\n"
              "To watch: a few marks slip in conservation-of-energy problems with springs.\n"
              "At home: ask him to explain one solved spring problem to you in his own words, 10 minutes, twice this week.\n"
              "He is on a good, consistent track.")},
    {"studentId": "student-kabir", "parentLang": "hi", "testId": "t3-work-energy", "testName": "Work-Energy",
     "createdAt": "2026-12-07T10:15:00.000000Z", "approvedAt": "2026-12-07T18:42:00.000000Z",
     "text": ("कबीर ने Work-Energy टेस्ट में 60 में से 31 अंक पाए।\n"
              "अच्छी बात: Work-energy theorem के सवालों में उसकी समझ अभी भी मज़बूत है।\n"
              "ध्यान देने की बात: पिछले दो टेस्ट से अंक कम हुए हैं, ख़ासकर Power और collisions में।\n"
              "घर पर: रोज़ 30 मिनट तय समय पर बिना फ़ोन के अभ्यास करने में उसका साथ दें।\n"
              "हम कक्षा में भी उस पर ध्यान दे रहे हैं, चिंता की बात नहीं है।")},
]

# Private doubts: visible to the student who asked and the teacher only.
DOUBTS = [
    ("student-diya", "Friction", "2026-11-24T16:05:00Z",
     "Why does static friction change value? I thought friction was always mu times N.",
     "Hint: mu*N is only the MAXIMUM static friction. Below that limit, static friction is exactly as big as it needs to be to stop slipping. What force is it balancing in your problem?"),
    ("student-kabir", "Friction", "2026-11-25T19:30:00Z",
     "Block on an incline with friction: when do I take friction up the slope vs down the slope?",
     "Hint: friction always opposes the relative motion (or the tendency of motion). First ask: without friction, which way would the block slide? Friction points the other way."),
    ("student-aarav", "Friction", "2026-11-26T18:10:00Z",
     "For two blocks stacked, does friction on the top block act forward or backward when I pull the bottom one?",
     "Hint: think about which way the top block would slip relative to the bottom block if the surface were frictionless. Friction on the top block opposes that relative slip."),
    ("student-diya", "Circular motion", "2026-11-27T17:45:00Z",
     "Is centrifugal force real? My book uses it in one problem and not in another.",
     "Hint: it depends on the frame. In the ground frame, only real forces appear and their sum is m*v^2/r towards the centre. Which frame is each book problem solved in?"),
    ("student-kabir", "Circular motion", "2026-11-28T21:00:00Z",
     "Car on a banked road: why is there a speed where no friction is needed?",
     "Hint: resolve the normal force. Its horizontal component can supply all of m*v^2/r by itself at one particular speed. Set N sin(theta) = m*v^2/r and N cos(theta) = mg and divide."),
    ("student-ishaan", "Conservation of energy", "2026-12-08T20:20:00Z",
     "Spring plus block on a rough floor: where do I put the friction work in the energy equation?",
     "Hint: write initial energy = final energy + work done against friction. Friction work is mu*m*g times the distance actually travelled, not the displacement."),
    ("student-kabir", "Conservation of energy", "2026-12-09T22:10:00Z",
     "In a vertical circle, why is the minimum speed at the bottom sqrt(5gR)?",
     "Hint: start at the top. The minimum speed there makes tension zero, so mg = m*v_top^2/R. Then use energy conservation between top and bottom with a height difference of 2R."),
    ("student-diya", "Conservation of energy", "2026-12-10T18:35:00Z",
     "When is mechanical energy NOT conserved? I keep using it in the wrong problems.",
     "Hint: mechanical energy is conserved only when non-conservative forces (friction, air drag, inelastic collisions) do no work. Before you write the equation, list every force and ask: does it do work, and is it conservative?"),
    ("student-aarav", "Projectile motion", "2026-11-10T17:00:00Z",
     "For a projectile thrown from a height, why can't I use the range formula?",
     "Hint: the range formula assumes it lands at the same height it was launched from. From a height, solve the vertical motion for time first, then multiply by the horizontal speed."),
    ("student-ishaan", "Power & collisions", "2026-12-11T19:50:00Z",
     "In a perfectly inelastic collision, where does the lost kinetic energy go?",
     "Hint: momentum is conserved but kinetic energy is not. The 'lost' energy goes into deformation, heat and sound. Try computing KE before and after for a simple case and compare."),
]

SEED_ACTIVITY = [
    ("2026-11-01T09:00:00.000000Z", "user", "Meera Iyer", "Created room JEE Physics — Batch A"),
    ("2026-11-08T17:00:00.000000Z", "user", "Meera Iyer", "Uploaded marks for Kinematics (4 students)"),
    ("2026-11-22T17:00:00.000000Z", "user", "Meera Iyer", "Uploaded marks for Laws of Motion (4 students)"),
    ("2026-12-06T17:00:00.000000Z", "user", "Meera Iyer", "Uploaded marks for Work-Energy (4 students)"),
    ("2026-12-07T10:15:00.000000Z", "agent", "Progress Agent", "Drafted 2 parent updates · pending approval"),
    ("2026-12-07T18:42:00.000000Z", "user", "Meera Iyer", "Approved 2 parent updates"),
]


def resolve_table(arg):
    if arg:
        return arg
    if os.environ.get("TABLE_NAME"):
        return os.environ["TABLE_NAME"]
    cfn = boto3.client("cloudformation", region_name=os.environ.get("AWS_REGION", "us-east-1"))
    stack = os.environ.get("STACK_NAME", "kaksha-rooms")
    outputs = cfn.describe_stacks(StackName=stack)["Stacks"][0]["Outputs"]
    return next(o["OutputValue"] for o in outputs if o["OutputKey"] == "TableName")


def seed():
    deleted = db.delete_room(ROOM_ID)
    print(f"cleared {deleted} items from {ROOM_ID}")

    db.put(ROOM_ID, "META", {
        "name": "JEE Physics — Batch A", "subject": "Physics",
        "teacherId": TEACHER["userId"], "createdAt": "2026-11-01T09:00:00.000000Z",
    })
    for m in [TEACHER, *STUDENTS, *PARENTS]:
        attrs = {k: v for k, v in m.items() if k != "pattern"}
        db.put(ROOM_ID, f"MEMBER#{m['userId']}", attrs)

    for sid, per_test in SCORES.items():
        for test, scores in zip(TESTS, per_test):
            topic_scores = {t: {"score": s, "maxScore": TOPIC_MAX} for t, s in zip(test["topics"], scores)}
            db.put_test_result(ROOM_ID, test["testId"], sid, {
                "testName": test["testName"], "date": test["date"],
                "score": sum(scores), "maxScore": TOPIC_MAX * len(scores),
                "topicScores": topic_scores,
            })

    names = {s["userId"]: s["name"] for s in STUDENTS}
    for i, u in enumerate(APPROVED):
        db.put_update(ROOM_ID, {
            "updateId": f"seed-{i + 1}", "studentId": u["studentId"], "studentName": names[u["studentId"]],
            "testId": u["testId"], "testName": u["testName"], "lang": u["parentLang"],
            "draftText": u["text"], "finalText": u["text"], "status": "approved",
            "approvedBy": TEACHER["userId"], "approvedByName": TEACHER["name"],
            "approvedAt": u["approvedAt"], "createdAt": u["createdAt"], "agent": "Progress Agent",
        })

    for i, (sid, topic, ts, question, answer) in enumerate(DOUBTS):
        db.put_doubt(ROOM_ID, {
            "doubtId": f"seed-{i + 1:02d}", "studentId": sid, "studentName": names[sid],
            "topic": topic, "question": question, "answer": answer, "stage": "hint",
            "turns": [{"role": "student", "text": question}, {"role": "agent", "text": answer, "stage": "hint"}],
            "createdAt": ts,
        })

    for i, (ts, actor, actor_name, action) in enumerate(SEED_ACTIVITY):
        db.put(ROOM_ID, f"ACTIVITY#{ts}#seed{i:02d}", {
            "activityId": f"seed{i:02d}", "actor": actor, "actorName": actor_name,
            "action": action, "createdAt": ts,
        })
    for sid, topic, ts, *_ in DOUBTS:
        db.put(ROOM_ID, f"ACTIVITY#{ts.replace('Z', '.000000Z')}#d-{sid[-4:]}", {
            "actor": "agent", "actorName": "Doubt Agent",
            "action": f"Answered a doubt in {topic}", "createdAt": ts,
        })

    print(f"seeded {ROOM_ID}: 1 teacher, {len(STUDENTS)} students, {len(PARENTS)} parents, "
          f"{len(TESTS)} tests, {len(APPROVED)} approved updates, {len(DOUBTS)} doubts")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--table")
    args = ap.parse_args()
    os.environ["TABLE_NAME"] = resolve_table(args.table)
    os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
    db.reset_table_cache()
    print(f"table: {os.environ['TABLE_NAME']}")
    seed()
