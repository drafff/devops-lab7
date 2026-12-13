from fastapi.testclient import TestClient

from user_server.main import app

client = TestClient(app)

# Существующие в БД пользователи
users = [
    {
        'id': 1,
        'name': 'Ivan Ivanov',
        'email': 'i.i.ivanov@mail.com',
    },
    {
        'id': 2,
        'name': 'Petr Petrov',
        'email': 'p.p.petrov@mail.com',
    },
]


def test_get_existed_user():
    response = client.get(
        "/api/v1/user", params={'email': users[0]['email']}
    )
    assert response.status_code == 200
    assert response.json() == users[0]


def test_get_unexisted_user():
    response = client.get(
        "/api/v1/user", params={'email': 'nonexistent@mail.com'}
    )
    assert response.status_code == 404


def test_create_user_with_valid_email():
    payload = {'name': 'Sergey Sergeev', 'email': 's.s.sergeev@mail.com'}
    response = client.post("/api/v1/user", json=payload)
    assert response.status_code in (200)


def test_create_user_with_exist_email():
    payload = {'name': 'Another Ivan', 'email': users[0]['email']}
    response = client.post("/api/v1/user", json=payload)
    assert response.status_code in (400)


def test_update_user_name():
    payload = {'email': users[1]['email'], 'name': 'Updated Name'}
    response = client.patch("/api/v1/user", json=payload)
    assert response.status_code == 200


def test_delete_user():
    response = client.delete(
        "/api/v1/user", params={'email': users[1]['email']}
    )
    assert response.status_code in (200)