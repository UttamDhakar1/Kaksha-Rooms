"""Small helpers shared by every HTTP handler (API Gateway HTTP API, payload v2)."""
import json
import logging
from decimal import Decimal

log = logging.getLogger()
log.setLevel(logging.INFO)


class HttpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _default(o):
    if isinstance(o, Decimal):
        return int(o) if o == o.to_integral_value() else float(o)
    if isinstance(o, set):
        return sorted(o)
    raise TypeError(f"not serialisable: {type(o)}")


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json"},
        "body": json.dumps(body, default=_default, ensure_ascii=False),
    }


def json_body(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        import base64
        raw = base64.b64decode(raw).decode("utf-8")
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        raise HttpError(400, "body must be JSON")


def raw_body(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        import base64
        raw = base64.b64decode(raw).decode("utf-8")
    return raw


def path_params(event):
    return event.get("pathParameters") or {}


def query(event):
    return event.get("queryStringParameters") or {}


def route(routes):
    """Build a Lambda handler from {"GET /path/{x}": fn(event) -> (status, body)}."""
    def handler(event, context):
        key = event.get("routeKey", "")
        fn = routes.get(key)
        if fn is None:
            return respond(404, {"error": f"no route for {key}"})
        try:
            status, body = fn(event)
            return respond(status, body)
        except HttpError as e:
            return respond(e.status, {"error": e.message})
        except Exception:
            log.exception("unhandled error on %s", key)
            return respond(500, {"error": "internal error"})
    return handler


def not_implemented(event):
    return 501, {"error": "not implemented yet", "route": event.get("routeKey")}
