"""Integration only. Pre-seed offsets for a new group at the approved boundary."""
import json
import os
from confluent_kafka import Consumer
from effects import connect, ingest, deliver, contact, mailpit


def main():
    if os.getenv("BILLING_TEST") != "yes":
        raise RuntimeError("integration only")
    os.umask(0o077)
    db = connect("/state/effects.db")
    c = Consumer({"bootstrap.servers": os.environ.get("KAFKA_BROKER_URL", "kafka:9092"), "group.id": "notification-v4",
                  "auto.offset.reset": "error", "enable.auto.commit": False,
                  "enable.auto.offset.store": False})
    c.subscribe(["billing.events.v1", "identity.events.v1"])
    try:
        while True:
            msg = c.poll(1)
            if msg is not None:
                if msg.error() or not msg.value() or len(msg.value()) > 65536:
                    raise RuntimeError("Inspect partition before resuming")
                ingest(db, msg.topic(), json.loads(msg.value()))
                if any(p.error for p in c.commit(message=msg, asynchronous=False)):
                    raise RuntimeError("Offset commit failed")
            deliver(db, contact, mailpit)
    finally:
        c.close()
        db.close()


if __name__ == "__main__":
    main()
