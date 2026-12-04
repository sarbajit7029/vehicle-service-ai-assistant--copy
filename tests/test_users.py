from app.core.security import hash_password
from app.db.models.user import User


def create_test_user(
    db,
    name,
    email,
    role="CUSTOMER",
):
    user = User(
        name=name,
        email=email,
        hashed_password=hash_password("TestPassword@123"),
        role=role,
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user


def get_auth_headers(client, email, password="TestPassword@123"):
    response = client.post(
        "/api/v1/auth/login",
        data={
            "username": email,
            "password": password,
        },
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def test_customer_can_view_own_profile(
    client,
    db,
    clean_database,
):
    customer = create_test_user(
        db,
        "Test Customer",
        "customer1@example.com",
    )

    headers = get_auth_headers(
        client,
        customer.email,
    )

    response = client.get(
        "/api/v1/users/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["id"] == customer.id
    assert response.json()["email"] == customer.email
    assert "hashed_password" not in response.json()


def test_customer_cannot_list_users(
    client,
    db,
    clean_database,
):
    customer = create_test_user(
        db,
        "Test Customer",
        "customer2@example.com",
    )

    headers = get_auth_headers(client, customer.email)

    response = client.get(
        "/api/v1/users",
        headers=headers,
    )

    assert response.status_code == 403


def test_customer_cannot_create_users(
    client,
    db,
    clean_database,
):
    customer = create_test_user(
        db,
        "Test Customer",
        "customer3@example.com",
    )

    headers = get_auth_headers(client, customer.email)

    response = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "name": "Another Customer",
            "email": "another@example.com",
            "password": "AnotherPassword@123",
            "role": "CUSTOMER",
            "is_active": True,
        },
    )

    assert response.status_code == 403


def test_customer_cannot_view_another_users_profile(
    client,
    db,
    clean_database,
):
    customer = create_test_user(
        db,
        "Customer One",
        "customer4@example.com",
    )

    another_user = create_test_user(
        db,
        "Customer Two",
        "customer5@example.com",
    )

    headers = get_auth_headers(client, customer.email)

    response = client.get(
        f"/api/v1/users/{another_user.id}",
        headers=headers,
    )

    assert response.status_code == 403


def test_admin_can_list_users(
    client,
    db,
    clean_database,
):
    admin = create_test_user(
        db,
        "Test Admin",
        "admin1@example.com",
        role="ADMIN",
    )

    create_test_user(
        db,
        "Test Customer",
        "customer6@example.com",
    )

    headers = get_auth_headers(client, admin.email)

    response = client.get(
        "/api/v1/users",
        headers=headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_admin_can_create_user(
    client,
    db,
    clean_database,
):
    admin = create_test_user(
        db,
        "Test Admin",
        "admin2@example.com",
        role="ADMIN",
    )

    headers = get_auth_headers(client, admin.email)

    response = client.post(
        "/api/v1/users",
        headers=headers,
        json={
            "name": "New Customer",
            "email": "newcustomer@example.com",
            "password": "NewPassword@123",
            "role": "CUSTOMER",
            "is_active": True,
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "newcustomer@example.com"
    assert "hashed_password" not in response.json()


def test_customer_cannot_change_own_role(
    client,
    db,
    clean_database,
):
    customer = create_test_user(
        db,
        "Test Customer",
        "customer7@example.com",
    )

    headers = get_auth_headers(client, customer.email)

    response = client.put(
        f"/api/v1/users/{customer.id}",
        headers=headers,
        json={
            "role": "ADMIN",
        },
    )

    assert response.status_code == 403


def test_admin_can_delete_another_user(
    client,
    db,
    clean_database,
):
    admin = create_test_user(
        db,
        "Test Admin",
        "admin3@example.com",
        role="ADMIN",
    )

    customer = create_test_user(
        db,
        "Test Customer",
        "customer8@example.com",
    )

    headers = get_auth_headers(client, admin.email)

    response = client.delete(
        f"/api/v1/users/{customer.id}",
        headers=headers,
    )

    assert response.status_code == 204


def test_admin_cannot_delete_own_account(
    client,
    db,
    clean_database,
):
    admin = create_test_user(
        db,
        "Test Admin",
        "admin4@example.com",
        role="ADMIN",
    )

    headers = get_auth_headers(client, admin.email)

    response = client.delete(
        f"/api/v1/users/{admin.id}",
        headers=headers,
    )

    assert response.status_code == 400