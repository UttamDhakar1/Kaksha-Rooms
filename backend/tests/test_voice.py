from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import boto3


def test_voice_link_uses_regional_s3_host(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]))
    from src.agents import voice

    session = boto3.Session(region_name="ap-south-1", aws_access_key_id="testing",
                            aws_secret_access_key="testing")
    monkeypatch.setattr(voice.boto3, "client", session.client)
    monkeypatch.setattr(voice, "_polly", None)
    monkeypatch.setattr(voice, "_s3", None)
    monkeypatch.setenv("AUDIO_BUCKET", "demo-audio")

    link = urlsplit(voice.presign("audio/demo-room/note.mp3"))
    assert link.hostname == "demo-audio.s3.ap-south-1.amazonaws.com"
    assert "/ap-south-1/s3/" in parse_qs(link.query)["X-Amz-Credential"][0]
    assert parse_qs(link.query)["X-Amz-Expires"] == ["3600"]
