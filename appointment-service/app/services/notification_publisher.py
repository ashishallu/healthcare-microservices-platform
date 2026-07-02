import json
import uuid

import redis.asyncio as redis

from app.config import settings

APPOINTMENTS_CHANNEL = "appointments"


class NotificationPublisher:
    """
    Publishes a fire-and-forget event to Redis when a booking is confirmed.
    The booking endpoint returns to the caller immediately after this call
    completes — it does NOT wait for anyone to consume the event. That's
    what makes this "asynchronous" rather than just a second synchronous
    call bolted onto the first.
    """

    def __init__(self, redis_url: str | None = None):
        self.redis_url = redis_url or settings.REDIS_URL

    async def publish_appointment_confirmed(self, appointment_id: uuid.UUID, patient_id: uuid.UUID) -> None:
        client = redis.from_url(self.redis_url)
        try:
            event = {
                "event": "appointment.confirmed",
                "appointment_id": str(appointment_id),
                "patient_id": str(patient_id),
            }
            await client.publish(APPOINTMENTS_CHANNEL, json.dumps(event))
        finally:
            await client.aclose()
