"""Retain the original group only for new_leads. Never run in integration."""
import asyncio
import json
import os
import ssl
from aiokafka import AIOKafkaConsumer
from tg_bot import send_alert


async def start_consuming():
    if os.getenv("ENABLE_LEGACY_LEADS") != "yes" or os.getenv("BILLING_TEST"):
        raise RuntimeError("Legacy leads disabled")
    consumer = AIOKafkaConsumer(
        "new_leads", bootstrap_servers=os.environ["KAFKA_URL"],
        group_id="notification-service-group-v2", auto_offset_reset="none",
        enable_auto_commit=False, security_protocol="SSL",
        ssl_context=ssl.create_default_context(cafile=os.environ["KAFKA_CA"]),
    )
    await consumer.start()
    try:
        async for record in consumer:
            lead = json.loads(record.value)
            await send_alert("Новая заявка!\n" + "\n".join(
                str(lead.get(k, "")) for k in ("hypothesis_id", "name", "contact")))
            await consumer.commit()
    finally:
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(start_consuming())
