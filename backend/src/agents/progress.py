"""Progress Agent: drafts a short parent update per student. Drafts are ALWAYS pending."""
import json
from concurrent.futures import ThreadPoolExecutor

from src.agents import bedrock


def _student_input(name, lang, tests):
    recent = tests[-3:]
    return {
        "firstName": (name or "The student").split()[0],
        "lang": lang if lang in ("en", "hi") else "en",
        "tests": [
            {
                "test": t.get("testName"), "date": t.get("date"),
                "score": int(t.get("score", 0)), "maxScore": int(t.get("maxScore", 0)),
                "topics": {k: f"{int(v['score'])}/{int(v['maxScore'])}" for k, v in (t.get("topicScores") or {}).items()},
            }
            for t in recent
        ],
    }


def draft_update(name, lang, tests):
    system = bedrock.load_prompt("progress")
    payload = _student_input(name, lang, tests)
    return bedrock.converse(system, json.dumps(payload, ensure_ascii=False))


def draft_many(jobs, max_workers=4):
    """jobs: list of dicts with name, lang, tests. Returns list of (job, text or None, error or None)."""
    def run(job):
        try:
            return job, draft_update(job["name"], job["lang"], job["tests"]), None
        except Exception as e:  # keep going for the other students
            return job, None, str(e)

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(run, jobs))
