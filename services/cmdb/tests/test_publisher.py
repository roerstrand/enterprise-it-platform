import uuid
from unittest.mock import MagicMock

from services.cmdb.messaging import publisher

def publish_and_get_message_id(monkeypatch):
    connection = MagicMock()
    monkeypatch.setattr(publisher.pika, "BlockingConnection", lambda parameters: connection)

    publisher.publish_event("cmdb_events", "ci.created", {"id": 1})

    channel = connection.channel.return_value
    return channel.basic_publish.call_args.kwargs["properties"].message_id

def test_publish_event_sets_valid_uuid_as_message_id(monkeypatch):
    message_id = publish_and_get_message_id(monkeypatch)

    assert str(uuid.UUID(message_id)) == message_id

def test_publish_event_twice_sets_different_message_ids(monkeypatch):
    first_message_id = publish_and_get_message_id(monkeypatch)
    second_message_id = publish_and_get_message_id(monkeypatch)

    assert first_message_id != second_message_id

