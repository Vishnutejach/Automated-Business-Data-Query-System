import json
import os
import urllib.request


def lambda_handler(event, context):
    webhook_url = os.getenv("AGENT_WEBHOOK_URL")
    payload = json.loads(os.getenv("AGENT_PAYLOAD_JSON", "{}"))

    if not webhook_url:
        return {
            "statusCode": 200,
            "body": json.dumps(
                {
                    "message": "No AGENT_WEBHOOK_URL configured; schedule fired successfully.",
                    "event": event,
                }
            ),
        }

    request = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        response_body = response.read().decode("utf-8")

    return {
        "statusCode": 200,
        "body": json.dumps(
            {
                "message": "Scheduled agent run dispatched.",
                "target_status": response.status,
                "target_body": response_body[:1000],
            }
        ),
    }
