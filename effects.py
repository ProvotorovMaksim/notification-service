"""Single-node integration Inbox. One private persistent directory per worker."""
import hashlib
import json
import os
import re
import smtplib
import sqlite3
import ssl
from email.message import EmailMessage
from uuid import UUID

import httpx

TYPES = {
    ("identity.events.v1", "identity.user.registered"): ("welcome", "user_id"),
    ("billing.events.v1", "billing.payment.succeeded"): ("payment", "payment_id"),
    ("billing.events.v1", "billing.refund.succeeded"): ("refund", "refund_id"),
}
TEXT = {
    "welcome": ("Добро пожаловать", "Ваша почта подтверждена."),
    "payment": ("Оплата получена", "Платёж подтверждён. Статус доступа смотрите в кабинете."),
    "refund": ("Возврат подтверждён", "Банк подтвердил возврат средств."),
}


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS inbox(id TEXT PRIMARY KEY, digest TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS effects(id TEXT PRIMARY KEY, uid INTEGER NOT NULL,
      template TEXT NOT NULL, state TEXT NOT NULL);
    """)
    return db


def ingest(db, topic, event):
    if not isinstance(event, dict) or type(event.get("schema_version")) is not int or event["schema_version"] != 1:
        raise ValueError("schema")
    rule = TYPES.get((topic, event.get("event_type")))
    if not rule:
        return
    eid = str(UUID(event["event_id"]))
    data = event["data"]
    uid = data["user_id"]
    template, field = rule
    ref = data[field]
    if type(uid) is not int or not 0 < uid <= 2147483647:
        raise ValueError("uid")
    if template == "refund":
        ref = str(UUID(ref))
    elif type(ref) is not int or ref <= 0:
        raise ValueError("reference")
    if type(data.get("duplicate_order", False)) is not bool:
        raise ValueError("flag")
    key = f"{template}:{ref}"
    digest = hashlib.sha256(json.dumps(event, sort_keys=True).encode()).hexdigest()
    with db:
        db.execute("INSERT OR IGNORE INTO inbox VALUES (?,?)", (eid, digest))
        if db.execute("SELECT digest FROM inbox WHERE id=?", (eid,)).fetchone() != (digest,):
            raise ValueError("event conflict")
        if template == "payment" and data.get("duplicate_order"):
            return
        db.execute("INSERT OR IGNORE INTO effects VALUES (?,?,?,'pending')", (key, uid, template))
        if db.execute("SELECT uid FROM effects WHERE id=?", (key,)).fetchone() != (uid,):
            raise ValueError("owner mismatch")


def deliver(db, lookup, send):
    row = db.execute("SELECT id,uid,template FROM effects WHERE state='pending' ORDER BY rowid LIMIT 1").fetchone()
    if not row:
        return False
    key, uid, template = row
    address = lookup(uid)
    if not re.fullmatch(r"[a-zA-Z0-9._+-]+@example\.org", address):
        raise ValueError("synthetic contacts only")
    with db:
        if not db.execute("UPDATE effects SET state='review' WHERE id=? AND state='pending'", (key,)).rowcount:
            return False
    send(address, *TEXT[template])
    with db:
        db.execute("UPDATE effects SET state='sent' WHERE id=?", (key,))
    return True


def contact(uid):
    with httpx.Client(base_url="https://identity:8443", trust_env=False,
                      verify=ssl.create_default_context(cafile="/ca.pem"), timeout=15) as client:
        with open(os.getenv("NOTIFICATION_SECRET_FILE", "/notification-secret")) as secret:
            grant = client.post("/oauth/token", data=dict(
                client_id="notification", client_secret=secret.read().strip(),
                grant_type="client_credentials", audience="identity", scope="identity:contact:read"))
        token = grant.raise_for_status().json()["access_token"]
        return client.get(f"/api/v2/identity/users/{uid}/contact",
                          headers={"Authorization": "Bearer " + token}).raise_for_status().json()["email"]


def mailpit(address, subject, body):
    if os.environ.get("BILLING_TEST") != "yes":
        raise RuntimeError("integration only")
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = "notification@example.org", address, subject
    msg.set_content(body)
    with smtplib.SMTP("mailpit", 1025, timeout=15) as smtp:
        smtp.starttls(context=ssl.create_default_context(cafile="/mail-ca"))
        smtp.send_message(msg)
