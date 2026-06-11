import json
import re


VALID_ROUTES = {"SQL", "INSIGHT", "RAG"}

SQL_PATTERNS = (
    r"\baverage\b",
    r"\bavg\b",
    r"\bcount\b",
    r"\bhow many\b",
    r"\bmaximum\b",
    r"\bminimum\b",
    r"\bmedian\b",
    r"\bpercent\b",
    r"\bsum\b",
    r"\btotal\b",
    r"\btop\s+\d+\b",
)

INSIGHT_PATTERNS = (
    r"\btrend\b",
    r"\bpattern\b",
    r"\binsight\b",
    r"\bwhy\b",
    r"\bdriver\b",
    r"\bcompare\b",
    r"\brecommend\b",
    r"\bopportunity\b",
    r"\brisk\b",
)

RAG_PATTERNS = (
    r"\bshow me\b",
    r"\bfind\b",
    r"\blookup\b",
    r"\bspecific\b",
    r"\brecord\b",
    r"\brow\b",
    r"\bdetails\b",
    r"\bwhich\b",
)


def classify_question(question):
    text = question.strip().lower()

    route_scores = {
        "SQL": sum(bool(re.search(pattern, text)) for pattern in SQL_PATTERNS),
        "INSIGHT": sum(bool(re.search(pattern, text)) for pattern in INSIGHT_PATTERNS),
        "RAG": sum(bool(re.search(pattern, text)) for pattern in RAG_PATTERNS),
    }

    route = max(route_scores, key=route_scores.get)
    return route if route_scores[route] else "INSIGHT"


def parse_body(event):
    body = event.get("body") if isinstance(event, dict) else event
    if isinstance(body, str):
        return json.loads(body or "{}")
    return body or {}


def response(status_code, payload):
    return {
        "statusCode": status_code,
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "content-type",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
            "Content-Type": "application/json",
        },
        "body": json.dumps(payload),
    }


def lambda_handler(event, context):
    if event.get("requestContext", {}).get("http", {}).get("method") == "OPTIONS":
        return response(204, {})

    try:
        payload = parse_body(event)
    except json.JSONDecodeError:
        return response(400, {"error": "Invalid JSON body"})

    question = str(payload.get("question", "")).strip()
    if not question:
        return response(400, {"error": "Missing question"})

    route = classify_question(question)
    return response(200, {"route": route, "source": "aws-lambda-router"})
