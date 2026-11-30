
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app import api


client = TestClient(api.app)



@pytest.fixture(autouse=True)
def clean_conversations():
    with api.conversation_lock:
        api.conversations.clear()
        api.booking_proposals.clear()

    yield

    with api.conversation_lock:
        api.conversations.clear()
        api.booking_proposals.clear()


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "SalonAI",
    }


def test_chat_endpoint(monkeypatch):
    def fake_agent_invoke(state):
        return {
            "messages": [
                *state["messages"],
                SimpleNamespace(content="Hello from SalonAI!"),
            ]
        }

    monkeypatch.setattr(
        api.agent,
        "invoke",
        fake_agent_invoke,
    )

    response = client.post(
        "/chat",
        json={"message": "Hello"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["response"] == "Hello from SalonAI!"
    assert data["session_id"]
    assert data["session_id"] in api.conversations


def test_chat_rejects_empty_message():
    response = client.post(
        "/chat",
        json={"message": "   "},
    )

    assert response.status_code == 422


def test_chat_rejects_unknown_session():
    response = client.post(
        "/chat",
        json={
            "session_id": "does-not-exist",
            "message": "Hello",
        },
    )

    assert response.status_code == 404


def test_confirmation_rejects_unknown_session():
    response = client.post(
        "/bookings/confirm",
        json={
            "session_id": "does-not-exist",
            "token": "ABCDEFGH",
        },
    )

    assert response.status_code == 404



def test_confirmation_rejects_invalid_token(monkeypatch):
    api.conversations["test-session"] = []

    # Simulate a token associated with this session.
    api.booking_proposals["INVALID"] = {
        "session_id": "test-session",
    }

    monkeypatch.setattr(
    api,
    "confirm_booking",
    lambda token, session_id=None: {
        "error": "Invalid or expired confirmation token."
    },
)

    response = client.post(
        "/bookings/confirm",
        json={
            "session_id": "test-session",
            "token": "INVALID",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "failed"
    assert data["appointment_id"] is None
    assert "Invalid or expired" in data["error"]


def test_confirmation_success(monkeypatch):
    api.conversations["test-session"] = []
    api.booking_proposals["ABCDEFGH"] = {
        "session_id": "test-session",
    }
    monkeypatch.setattr(
    api,
    "confirm_booking",
    lambda token, session_id=None: {
        "status": "confirmed",
        "appointment_id": 123,
        "message": "Appointment booked successfully.",
    },
)

    response = client.post(
        "/bookings/confirm",
        json={
            "session_id": "test-session",
            "token": "ABCDEFGH",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "confirmed"
    assert data["appointment_id"] == 123

    assert len(api.conversations["test-session"]) == 1
    assert "Booking confirmed" in (
        api.conversations["test-session"][0].content
    )


def test_confirmation_rejects_other_session_token(monkeypatch):
    api.conversations["session-a"] = []
    api.conversations["session-b"] = []

    # Session A owns this confirmation token.
    api.booking_proposals["ABCDEFGH"] = {
        "session_id": "session-a",
    }

    def should_not_confirm(token):
        pytest.fail(
            "confirm_booking must not be called "
            "for another session's token"
        )

    monkeypatch.setattr(
        api,
        "confirm_booking",
        should_not_confirm,
    )

    response = client.post(
        "/bookings/confirm",
        json={
            "session_id": "session-b",
            "token": "ABCDEFGH",
        },
    )

    assert response.status_code == 403

    # The legitimate owner must retain its token.
    assert (
    api.booking_proposals["ABCDEFGH"]["session_id"]
    == "session-a"
)


def test_chat_response_includes_booking_names(
    monkeypatch,
    db_session,
):
    token = "TEST1234"
    session_id = "test-session"

    # Use the IDs created by the test database fixture.
    stylist_id = db_session["stylist_id"]
    service_id = db_session["service_id"]

    # Register a booking proposal owned by this session.
    api.booking_proposals[token] = {
        "stylist_id": stylist_id,
        "service_id": service_id,
        "start_local": "2030-01-15T10:00:00",
        "session_id": session_id,
    }

    # Register the conversation.
    api.conversations[session_id] = []

    # Avoid calling the real Ollama model during this test.
    def fake_agent_invoke(state):
        return {
            "messages": [
                *state["messages"],
                SimpleNamespace(
                    content="Your appointment is ready."
                ),
            ]
        }

    monkeypatch.setattr(
        api.agent,
        "invoke",
        fake_agent_invoke,
    )

    response = client.post(
        "/chat",
        json={
            "session_id": session_id,
            "message": "Prepare my appointment",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["session_id"] == session_id
    assert data["response"] == "Your appointment is ready."

    proposal = data["booking_proposal"]

    assert proposal is not None
    assert proposal["token"] == token
    assert proposal["stylist_id"] == stylist_id
    assert proposal["stylist_name"] == "Emma"
    assert proposal["service_id"] == service_id
    assert proposal["service_name"] == "Women's Haircut"
    assert proposal["start_local"] == "2030-01-15T10:00:00"
