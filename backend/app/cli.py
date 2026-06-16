import argparse
import getpass
import re
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from app.core.security import hash_password
from app.core.config import settings
from app.db import SessionLocal
from app.models import Organization, User

def slugify(value: str) -> str:
    value = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return value or "organization"

def check_db() -> None:
    with SessionLocal() as db:
        value = db.execute(text("SELECT 1")).scalar_one()
        print(f"Database connection successful: {value}")

def user_count() -> None:
    with SessionLocal() as db:
        print(db.query(User).count())

def bootstrap_admin(args: argparse.Namespace) -> None:
    password = args.password or getpass.getpass("Initial administrator password: ")
    confirm = args.password or getpass.getpass("Confirm administrator password: ")
    if password != confirm:
        raise SystemExit("Passwords do not match")
    with SessionLocal() as db:
        if db.query(User).filter(User.email == args.email.lower()).first():
            print("Administrator already exists; no changes made.")
            return
        slug = slugify(args.organization)
        org = db.query(Organization).filter(Organization.slug == slug).one_or_none()
        if org is None:
            org = Organization(name=args.organization, slug=slug)
            db.add(org)
            db.flush()
        user = User(
            organization_id=org.id,
            email=args.email.lower(),
            full_name=args.name,
            password_hash=hash_password(password),
            role="super_admin",
            custom_permissions=[],
            must_change_password=False,
        )
        db.add(user)
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise SystemExit(f"Could not create administrator: {exc}") from exc
        print(f"Administrator created: {user.email} / organization: {org.name}")

def google_config_status() -> None:
    configured = bool(settings.google_client_id and settings.google_client_secret)
    client_hint = "not set"
    if settings.google_client_id:
        suffix = settings.google_client_id[-24:] if len(settings.google_client_id) > 24 else settings.google_client_id
        client_hint = f"...{suffix}"
    print(f"Google Cloud project ID: {settings.google_cloud_project_id or 'not set'}")
    print(f"Google Workspace organisation: {settings.google_workspace_organization or 'not set'}")
    print(f"Google OAuth configured: {'yes' if configured else 'no'}")
    print(f"Client ID: {client_hint}")
    print(f"Redirect URI: {settings.google_redirect_uri}")
    print(f"Scopes: {settings.google_scopes}")
    if not configured:
        raise SystemExit(2)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI for Google Drive administration CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check-db")
    sub.add_parser("user-count")
    sub.add_parser("google-config-status")
    bootstrap = sub.add_parser("bootstrap-admin")
    bootstrap.add_argument("--email", required=True)
    bootstrap.add_argument("--name", required=True)
    bootstrap.add_argument("--organization", required=True)
    bootstrap.add_argument("--password")
    args = parser.parse_args()
    if args.command == "check-db":
        check_db()
    elif args.command == "user-count":
        user_count()
    elif args.command == "bootstrap-admin":
        bootstrap_admin(args)
    elif args.command == "google-config-status":
        google_config_status()

if __name__ == "__main__":
    main()
