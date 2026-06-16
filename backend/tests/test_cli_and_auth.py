import argparse

import pytest

from app import cli
from app.core.config import settings
from app.db import SessionLocal
from app.models import Organization, User


def test_slugify_and_basic_cli_commands(capsys):
    assert cli.slugify("Next Toppers & AI") == "next-toppers-ai"
    assert cli.slugify("***") == "organization"

    cli.check_db()
    assert "Database connection successful: 1" in capsys.readouterr().out

    cli.user_count()
    assert capsys.readouterr().out.strip() == "1"


def test_bootstrap_admin_create_and_duplicate(capsys):
    args = argparse.Namespace(
        email="owner@example.com",
        name="Owner User",
        organization="Owner Org",
        password="StrongOwner123!",
    )
    cli.bootstrap_admin(args)
    created_output = capsys.readouterr().out
    assert "Administrator created: owner@example.com" in created_output

    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "owner@example.com").one()
        org = db.query(Organization).filter(Organization.id == user.organization_id).one()
        assert user.role == "super_admin"
        assert org.slug == "owner-org"

    cli.bootstrap_admin(args)
    assert "Administrator already exists" in capsys.readouterr().out


def test_bootstrap_admin_password_mismatch(monkeypatch):
    values = iter(["StrongPass123!", "DifferentPass123!"])
    monkeypatch.setattr(cli.getpass, "getpass", lambda _prompt: next(values))
    args = argparse.Namespace(
        email="mismatch@example.com",
        name="Mismatch",
        organization="Mismatch Org",
        password=None,
    )
    with pytest.raises(SystemExit, match="Passwords do not match"):
        cli.bootstrap_admin(args)


def test_google_config_status_configured_and_missing(monkeypatch, capsys):
    monkeypatch.setattr(settings, "google_client_id", "client.apps.googleusercontent.com")
    monkeypatch.setattr(settings, "google_client_secret", "secret")
    monkeypatch.setattr(settings, "google_cloud_project_id", "project-id")
    monkeypatch.setattr(settings, "google_workspace_organization", "example.com")
    cli.google_config_status()
    output = capsys.readouterr().out
    assert "Google OAuth configured: yes" in output
    assert "project-id" in output
    assert "example.com" in output

    monkeypatch.setattr(settings, "google_client_id", "")
    monkeypatch.setattr(settings, "google_client_secret", "")
    with pytest.raises(SystemExit) as exc:
        cli.google_config_status()
    assert exc.value.code == 2
    assert "Google OAuth configured: no" in capsys.readouterr().out


def _login(client):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_auth_rejects_wrong_password_and_missing_token(client):
    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "WrongPassword123!"},
    )
    assert wrong.status_code == 401

    missing = client.get("/api/v1/auth/me")
    assert missing.status_code == 401


def test_change_password_and_login_with_new_password(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}

    wrong = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "WrongPassword123!", "new_password": "NewStrongPass123!"},
    )
    assert wrong.status_code == 400

    changed = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass123!"},
    )
    assert changed.status_code == 200

    relogin = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "NewStrongPass123!"},
    )
    assert relogin.status_code == 200


def test_password_reset_and_ai_profile(client):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}

    profile = client.put(
        "/api/v1/auth/me/ai-profile",
        headers=headers,
        json={
            "preferred_language": "hindi",
            "approved_facts": ["Created the product idea"],
        },
    )
    assert profile.status_code == 200
    assert profile.json()["personal_ai_profile"]["preferred_language"] == "hindi"

    requested = client.post(
        "/api/v1/auth/request-password-reset",
        json={"email": "admin@example.com"},
    )
    assert requested.status_code == 200
    reset_token = requested.json()["development_token"]
    assert reset_token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "ResetStrong123!"},
    )
    assert reset.status_code == 200

    reused = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "AnotherStrong123!"},
    )
    assert reused.status_code == 400
