from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

import src.app as app_module


TEST_ACTIVITIES = {
    "Chess Club": {
        "description": "Play chess",
        "schedule": "Fridays",
        "max_participants": 12,
        "participants": ["existing@example.com"],
    }
}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "activities", deepcopy(TEST_ACTIVITIES))
    with TestClient(app_module.app) as test_client:
        yield test_client


def test_root_redirects_to_the_web_page(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == expected_location


def test_list_activities(client):
    # Arrange
    expected_activities = deepcopy(TEST_ACTIVITIES)

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json() == expected_activities


def test_signup_updates_activity(client):
    # Arrange
    email = "new@example.com"

    # Act
    response = client.post(
        "/activities/Chess Club/signup", params={"email": email}
    )
    activities = client.get("/activities").json()

    # Assert
    assert response.status_code == 200
    assert response.json() == {"message": "Signed up new@example.com for Chess Club"}
    assert activities["Chess Club"]["participants"] == [
        "existing@example.com",
        "new@example.com",
    ]


@pytest.mark.parametrize(
    ("path", "params", "status_code", "detail"),
    [
        ("/activities/Chess Club/signup", {"email": "existing@example.com"}, 400,
         "Student already signed up for this activity"),
        ("/activities/Unknown/signup", {"email": "new@example.com"}, 404,
         "Activity not found"),
        ("/activities/Chess Club/signup", {}, 422, None),
    ],
)
def test_rejected_signup_does_not_change_activities(
    client, path, params, status_code, detail
):
    # Arrange
    expected_activities = deepcopy(TEST_ACTIVITIES)

    # Act
    response = client.post(path, params=params)
    activities = client.get("/activities").json()

    # Assert
    assert response.status_code == status_code
    if detail is not None:
        assert response.json()["detail"] == detail
    assert activities == expected_activities


def test_unregister_updates_activity(client):
    # Arrange
    email = "existing@example.com"

    # Act
    response = client.delete(
        "/activities/Chess Club/participants",
        params={"email": email},
    )
    activities = client.get("/activities").json()

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered existing@example.com from Chess Club"
    }
    assert activities["Chess Club"]["participants"] == []


@pytest.mark.parametrize(
    ("path", "params", "status_code", "detail"),
    [
        ("/activities/Unknown/participants", {"email": "existing@example.com"}, 404,
         "Activity not found"),
        ("/activities/Chess Club/participants", {"email": "absent@example.com"}, 404,
         "Student not signed up for this activity"),
        ("/activities/Chess Club/participants", {}, 422, None),
    ],
)
def test_rejected_unregister_does_not_change_activities(
    client, path, params, status_code, detail
):
    # Arrange
    expected_activities = deepcopy(TEST_ACTIVITIES)

    # Act
    response = client.delete(path, params=params)
    activities = client.get("/activities").json()

    # Assert
    assert response.status_code == status_code
    if detail is not None:
        assert response.json()["detail"] == detail
    assert activities == expected_activities
