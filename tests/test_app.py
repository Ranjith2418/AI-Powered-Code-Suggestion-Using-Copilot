import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


TEST_ACTIVITY = "Test Activity"
TEST_PARTICIPANT = "student@example.com"


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def test_activity(monkeypatch):
    activity = {
        "description": "Activity used by API tests",
        "schedule": "Mondays at 3:00 PM",
        "max_participants": 5,
        "participants": [TEST_PARTICIPANT, "another@example.com"],
    }
    monkeypatch.setitem(activities, TEST_ACTIVITY, activity)
    return activity


def test_root_redirects_to_static_app(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(client, test_activity):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json()[TEST_ACTIVITY] == test_activity


def test_signup_adds_participant(client, test_activity):
    response = client.post(
        f"/activities/{TEST_ACTIVITY}/signup",
        params={"email": "newstudent@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up newstudent@example.com for {TEST_ACTIVITY}"
    }
    assert test_activity["participants"] == [
        TEST_PARTICIPANT,
        "another@example.com",
        "newstudent@example.com",
    ]


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown/signup",
        params={"email": "newstudent@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_participant(client, test_activity):
    response = client.post(
        f"/activities/{TEST_ACTIVITY}/signup",
        params={"email": TEST_PARTICIPANT},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Student already signed up for this activity"
    )
    assert test_activity["participants"].count(TEST_PARTICIPANT) == 1


def test_unregister_removes_participant(client, test_activity):
    response = client.delete(
        f"/activities/{TEST_ACTIVITY}/participants",
        params={"email": TEST_PARTICIPANT},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {TEST_PARTICIPANT} from {TEST_ACTIVITY}"
    }
    assert test_activity["participants"] == ["another@example.com"]


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown/participants",
        params={"email": TEST_PARTICIPANT},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_unregistered_participant(client, test_activity):
    response = client.delete(
        f"/activities/{TEST_ACTIVITY}/participants",
        params={"email": "outsider@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Student is not signed up for this activity"
    )
    assert test_activity["participants"] == [
        TEST_PARTICIPANT,
        "another@example.com",
    ]
