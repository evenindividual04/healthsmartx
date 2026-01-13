"""Tests for authentication module."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


class TestAuth:
    """Tests for authentication endpoints."""

    def test_login_success(self):
        """Login with valid credentials returns token."""
        response = client.post(
            "/auth/login",
            data={"username": "doctor1", "password": "doctor123"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_login_invalid_password(self):
        """Login with wrong password returns 401."""
        response = client.post(
            "/auth/login",
            data={"username": "doctor1", "password": "wrongpassword"},
        )
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]

    def test_login_invalid_username(self):
        """Login with unknown username returns 401."""
        response = client.post(
            "/auth/login",
            data={"username": "unknownuser", "password": "anypassword"},
        )
        
        assert response.status_code == 401

    def test_get_me_authenticated(self):
        """Get current user with valid token."""
        # First login
        login_resp = client.post(
            "/auth/login",
            data={"username": "patient1", "password": "patient123"},
        )
        token = login_resp.json()["access_token"]
        
        # Then get /me
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["username"] == "patient1"
        assert data["role"] == "patient"

    def test_get_me_unauthenticated(self):
        """Get current user without token returns 401."""
        response = client.get("/auth/me")
        
        assert response.status_code == 401

    def test_get_me_invalid_token(self):
        """Get current user with invalid token returns 401."""
        response = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer invalidtoken"},
        )
        
        assert response.status_code == 401

    def test_register_new_user(self):
        """Register a new user successfully."""
        response = client.post(
            "/auth/register",
            json={
                "username": "testuser1",
                "password": "testpass123",
                "role": "patient",
            },
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["username"] == "testuser1"
        assert data["role"] == "patient"

    def test_register_duplicate_username(self):
        """Register with existing username fails."""
        # Register first user
        client.post(
            "/auth/register",
            json={
                "username": "duplicateuser",
                "password": "testpass123",
                "role": "patient",
            },
        )
        
        # Try to register again
        response = client.post(
            "/auth/register",
            json={
                "username": "duplicateuser",
                "password": "different123",
                "role": "doctor",
            },
        )
        
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]


class TestRoleBasedAccess:
    """Tests for role-based access control."""

    def test_patient_token(self):
        """Patient can authenticate and access their info."""
        login_resp = client.post(
            "/auth/login",
            data={"username": "patient1", "password": "patient123"},
        )
        assert login_resp.status_code == 200
        assert "access_token" in login_resp.json()

    def test_doctor_token(self):
        """Doctor can authenticate and access their info."""
        login_resp = client.post(
            "/auth/login",
            data={"username": "doctor1", "password": "doctor123"},
        )
        assert login_resp.status_code == 200
        
        token = login_resp.json()["access_token"]
        me_resp = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_resp.json()["role"] == "doctor"

    def test_admin_token(self):
        """Admin can authenticate and access their info."""
        login_resp = client.post(
            "/auth/login",
            data={"username": "admin", "password": "admin123"},
        )
        assert login_resp.status_code == 200
        
        token = login_resp.json()["access_token"]
        me_resp = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me_resp.json()["role"] == "admin"
