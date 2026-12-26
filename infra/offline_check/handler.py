import json
import os
import time
from datetime import datetime, timedelta, timezone

import boto3

LIMA = timezone(timedelta(hours=-5))
# El edge manda su estado cada 15 s (D43): tres faltas seguidas es que no volvió.
SILENCE_S = 45

iot = boto3.client("iot-data")
sns = boto3.client("sns")


def last_signal(thing: str) -> float:
    try:
        shadow = json.loads(iot.get_thing_shadow(thingName=thing)["payload"].read())
    except iot.exceptions.ResourceNotFoundException:
        return 0
    # Cada envío del edge lleva sent_at. Se usa la hora en que AWS lo recibió, no la del equipo.
    return shadow["metadata"].get("reported", {}).get("sent_at", {}).get("timestamp", 0)


def handler(event, context):
    for record in event["Records"]:
        body = json.loads(record["body"])
        thing = body["clientId"]
        if time.time() - last_signal(thing) < SILENCE_S:
            continue
        since = datetime.fromtimestamp(body["timestamp"] / 1000, LIMA).strftime("%H:%M")
        sns.publish(TopicArn=os.environ["TOPIC_ARN"], Subject=f"{thing} sin conexion",
                    Message=f"{thing} está sin conexión desde las {since}. El evento puede seguir: los videos se suben cuando vuelva internet.")
