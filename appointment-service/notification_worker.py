"""
Standalone worker process (run as its own container in docker-compose,
NOT imported by the FastAPI app). Subscribes to the 'appointments' Redis
channel and reacts to confirmation events published by the booking
endpoint.

This is the piece that makes the system genuinely event-driven: the
booking request in routers/appointments.py returns to the client as soon
as it publishes the event — it never waits for this worker to run.

Run manually with:  python notification_worker.py
"""
import asyncio
import json
import logging

import redis.asyncio as redis

from app.config import settings
from app.services.notification_publisher import APPOINTMENTS_CHANNEL

logging.basicConfig(level=logging.INFO, format="%(asctime)s [worker] %(message)s")
logger = logging.getLogger(__name__)


async def listen() -> None:
    client = redis.from_url(settings.REDIS_URL)
    pubsub = client.pubsub()
    await pubsub.subscribe(APPOINTMENTS_CHANNEL)
    logger.info(f"Subscribed to '{APPOINTMENTS_CHANNEL}', waiting for events...")

    async for message in pubsub.listen():
        if message["type"] != "message":
            continue
        try:
            event = json.loads(message["data"])
        except (json.JSONDecodeError, TypeError):
            logger.warning(f"Ignoring malformed message: {message['data']!r}")
            continue

        if event.get("event") == "appointment.confirmed":
            # In a real system this is where you'd call an email/SMS
            # provider. For this project, logging is the "notification".
            logger.info(
                f"Notify patient {event['patient_id']}: "
                f"appointment {event['appointment_id']} confirmed"
            )
        else:
            logger.info(f"Unhandled event type: {event.get('event')}")


if __name__ == "__main__":
    try:
        asyncio.run(listen())
    except KeyboardInterrupt:
        logger.info("Shutting down.")
