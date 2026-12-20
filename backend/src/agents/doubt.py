"""Doubt Agent: hint first, full solution on the second ask. Tags the topic."""
import re

from src.agents import bedrock

DEFAULT_TOPICS = [
    "1D motion", "Projectile motion", "Relative motion", "Free-body diagrams", "Friction",
    "Circular motion", "Work-energy theorem", "Conservation of energy", "Power & collisions",
    "Torque", "Moment of inertia", "Rolling motion",
]


def _system(topics):
    return bedrock.load_prompt("doubt").replace("{topics}", ", ".join(topics or DEFAULT_TOPICS))


def parse_reply(text, fallback_topic="General"):
    m = re.match(r"\s*TOPIC:\s*(.+?)\s*(?:\n|$)", text, flags=re.IGNORECASE)
    if not m:
        return fallback_topic, text.strip()
    topic = m.group(1).strip().strip("*").strip()[:60] or fallback_topic
    return topic, text[m.end():].strip()


def answer(turns, topics=None):
    """turns: [{"role": "student"|"agent", "text": ...}], last one is the student's.
    Returns (topic, answer_text, stage)."""
    student_turns = sum(1 for t in turns if t["role"] == "student")
    stage = "hint" if student_turns <= 1 else "solution"
    messages = []
    for t in turns:
        role = "user" if t["role"] == "student" else "assistant"
        text = t["text"]
        if role == "assistant":
            text = f"TOPIC: {t.get('topic', 'General')}\n\n{text}"
        messages.append({"role": role, "content": [{"text": text}]})
    if stage == "solution":
        messages[-1]["content"][0]["text"] += "\n\n(Student is asking again: give the full step-by-step solution now.)"
    reply = bedrock.converse(_system(topics), None, messages=messages, temperature=0.3)
    topic, body = parse_reply(reply)
    return topic, body, stage
