"""Optional Polly voice note for an APPROVED parent update. Never blocks approval."""
import logging
import os

import boto3
from botocore.config import Config

log = logging.getLogger()

# Kajal (neural) speaks hi-IN and en-IN; Aditi (standard) is the fallback.
VOICES = [("Kajal", "neural"), ("Aditi", "standard")]
LANG_CODE = {"hi": "hi-IN", "en": "en-IN"}

_polly = _s3 = None


def _clients():
    global _polly, _s3
    if _polly is None:
        _polly = boto3.client("polly")
        # Sign against the bucket's regional host, including for newly created buckets.
        _s3 = boto3.client("s3", config=Config(
            signature_version="s3v4", s3={"addressing_style": "virtual"},
        ))
    return _polly, _s3


def synthesize(room_id, update_id, text, lang):
    """Returns the S3 key of the MP3, or None if synthesis failed."""
    bucket = os.environ.get("AUDIO_BUCKET")
    if not bucket or not text:
        return None
    polly, s3 = _clients()
    for voice, engine in VOICES:
        try:
            resp = polly.synthesize_speech(
                Text=text[:2900], OutputFormat="mp3", VoiceId=voice, Engine=engine,
                LanguageCode=LANG_CODE.get(lang, "hi-IN"),
            )
            key = f"audio/{room_id}/{update_id}.mp3"
            s3.put_object(Bucket=bucket, Key=key, Body=resp["AudioStream"].read(), ContentType="audio/mpeg")
            return key
        except Exception as e:
            log.warning("polly %s/%s failed: %s", voice, engine, e)
    return None


def presign(key, expires=3600):
    bucket = os.environ.get("AUDIO_BUCKET")
    if not bucket or not key:
        return None
    _, s3 = _clients()
    return s3.generate_presigned_url("get_object", Params={"Bucket": bucket, "Key": key}, ExpiresIn=expires)
