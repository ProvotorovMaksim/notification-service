from uuid import uuid4
import pytest
from effects import TYPES, connect, ingest, deliver


def fixture(kind):
    topic, name = list(TYPES)[kind]
    return topic, dict(event_id=str(uuid4()), schema_version=1, event_type=name,
                       data=dict(user_id=3, payment_id=1, refund_id=str(uuid4())))


@pytest.mark.parametrize("kind", [0, 1, 2])
def test_replay(tmp_path, kind):
    path = tmp_path / "test.db"
    db = connect(path)
    topic, event = fixture(kind)
    for _ in range(100):
        ingest(db, topic, event)
    ingest(db, topic, dict(event, event_id=str(uuid4())))
    db.close()
    db = connect(path)
    sent = []
    for _ in range(3):
        deliver(db, lambda _: "user@example.org", lambda *args: sent.append(args))
    assert len(sent) == 1
    assert db.execute("select count(*) from inbox").fetchone() == (2,)
    assert db.execute("select state from effects").fetchall() == [("sent",)]


def test_unknown():
    db = connect(":memory:")
    topic, event = fixture(1)
    ingest(db, topic, event)
    with pytest.raises(ValueError):
        deliver(db, lambda _: "invalid", None)
    with pytest.raises(TimeoutError):
        deliver(db, lambda _: "user@example.org", lambda *_: (_ for _ in ()).throw(TimeoutError()))
    assert not deliver(db, None, None)
    assert db.execute("select state from effects").fetchone() == ("review",)


def test_filters():
    db = connect(":memory:")
    topic, event = fixture(1)
    ingest(db, "identity.events.v1", event)
    event["data"]["duplicate_order"] = True
    ingest(db, topic, event)
    event["data"]["duplicate_order"] = False
    with pytest.raises(ValueError):
        ingest(db, topic, event)
    assert not deliver(db, None, None)
