"""Thin wrapper over Bedrock Converse. Model comes from BEDROCK_MODEL_ID (never hardcoded)."""
import logging
import os
import random
import time
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

log = logging.getLogger()

MAX_TOKENS = 800        # CLAUDE.md: maxTokens <= 800
DEFAULT_TEMPERATURE = 0.3  # CLAUDE.md: temperature <= 0.4
RETRYABLE = {"ThrottlingException", "ServiceUnavailableException", "ModelNotReadyException",
             "InternalServerException", "TooManyRequestsException"}
PROMPTS_DIR = Path(__file__).resolve().parents[2] / "agents" / "prompts"

_client = None


def client():
    global _client
    if _client is None:
        _client = boto3.client(
            "bedrock-runtime",
            region_name=os.environ.get("AWS_REGION", "us-east-1"),
            config=Config(retries={"max_attempts": 2, "mode": "standard"}, read_timeout=25),
        )
    return _client


def load_prompt(name):
    return (PROMPTS_DIR / f"{name}.md").read_text(encoding="utf-8")


def converse(system, user_text, temperature=DEFAULT_TEMPERATURE, max_tokens=MAX_TOKENS,
             messages=None, attempts=4):
    """Send one turn (or a prepared message list) and return the reply text."""
    temperature = min(temperature, 0.4)
    max_tokens = min(max_tokens, MAX_TOKENS)
    msgs = messages or [{"role": "user", "content": [{"text": user_text}]}]
    for attempt in range(1, attempts + 1):
        try:
            resp = client().converse(
                modelId=os.environ["BEDROCK_MODEL_ID"],
                system=[{"text": system}],
                messages=msgs,
                inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
            )
            parts = resp["output"]["message"]["content"]
            return "".join(p.get("text", "") for p in parts).strip()
        except ClientError as e:
            code = e.response.get("Error", {}).get("Code", "")
            if code in RETRYABLE and attempt < attempts:
                delay = min(8, 0.8 * 2 ** (attempt - 1)) + random.random() * 0.5
                log.warning("bedrock %s, retry %d in %.1fs", code, attempt, delay)
                time.sleep(delay)
                continue
            raise
