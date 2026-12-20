"""Class Insights agent: 'the class is stuck on X'. Validates model JSON, falls back to a rule-based card."""
import json
import logging
import re
from collections import Counter, defaultdict

from src.agents import bedrock

log = logging.getLogger()


def build_input(test_results, doubts):
    acc = defaultdict(lambda: [0.0, 0.0, set()])
    for r in test_results:
        for topic, s in (r.get("topicScores") or {}).items():
            a = acc[topic]
            a[0] += float(s["score"])
            a[1] += float(s["maxScore"])
            a[2].add(r.get("studentId"))
    averages = {t: {"avgPercent": round(100 * a[0] / a[1]) if a[1] else 0, "students": len(a[2])}
                for t, a in acc.items()}
    return {
        "topicAverages": averages,
        "doubts": [{"topic": d.get("topic", "General"), "question": d.get("question", "")[:300]} for d in doubts[:40]],
    }


def _extract_json(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            return json.loads(m.group(0))
        raise


def validate(obj):
    if not isinstance(obj, dict) or not isinstance(obj.get("summary"), str) or not obj["summary"].strip():
        raise ValueError("missing summary")
    topics = obj.get("stuckTopics")
    if not isinstance(topics, list) or not topics:
        raise ValueError("missing stuckTopics")
    clean = []
    for t in topics[:3]:
        if not isinstance(t, dict) or not all(isinstance(t.get(k), str) and t[k].strip()
                                              for k in ("topic", "evidence", "suggestion")):
            raise ValueError("bad stuckTopics entry")
        clean.append({k: t[k].strip()[:400] for k in ("topic", "evidence", "suggestion")})
    return {"summary": obj["summary"].strip()[:600], "stuckTopics": clean}


def fallback(data):
    """Deterministic card when the model is unavailable or returns bad JSON."""
    counts = Counter(d["topic"] for d in data["doubts"])
    avgs = data["topicAverages"]
    def badness(t):
        return (100 - avgs.get(t, {}).get("avgPercent", 70)) + 8 * counts.get(t, 0)
    ranked = sorted(set(avgs) | set(counts), key=badness, reverse=True)[:3]
    stuck = [{
        "topic": t,
        "evidence": f"Class average {avgs[t]['avgPercent']}%" if t in avgs else "Not tested yet",
        "suggestion": "Do one worked example on the board, then a 3-question quick check.",
    } for t in ranked]
    for s, t in zip(stuck, ranked):
        if counts.get(t):
            s["evidence"] += f"; {counts[t]} doubts asked"
    summary = f"The class looks most stuck on {ranked[0]}." if ranked else "Not enough data yet."
    return {"summary": summary, "stuckTopics": stuck}


def generate(test_results, doubts):
    """Returns (insight dict, source) where source is 'ai' or 'fallback'."""
    data = build_input(test_results, doubts)
    if not data["topicAverages"] and not data["doubts"]:
        return {"summary": "Not enough data yet: upload marks or wait for doubts.", "stuckTopics": []}, "fallback"
    try:
        reply = bedrock.converse(bedrock.load_prompt("insights"), json.dumps(data, ensure_ascii=False),
                                 temperature=0.2)
        return validate(_extract_json(reply)), "ai"
    except Exception as e:
        log.warning("insights fell back: %s", e)
        return fallback(data), "fallback"
