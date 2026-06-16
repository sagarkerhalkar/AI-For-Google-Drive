ROLE_PERMISSIONS: dict[str, set[str]] = {
    "super_admin": {"*"},
    "org_admin": {
        "users.view", "users.manage", "audit.view", "organization.view",
        "google.connect", "google.files.view", "google.files.export",
        "drive.ledger.view", "analytics.view", "settings.manage", "ai.chat",
    },
    "manager": {
        "users.view", "organization.view", "google.connect", "google.files.view",
        "google.files.export", "drive.ledger.view", "analytics.view", "ai.chat",
    },
    "user": {
        "organization.view", "google.connect", "google.files.view",
        "google.files.export", "drive.ledger.view", "ai.chat",
    },
    "viewer": {"organization.view", "google.files.view", "drive.ledger.view", "ai.chat"},
    "auditor": {"organization.view", "audit.view", "drive.ledger.view", "analytics.view", "ai.chat"},
}


def effective_permissions(role: str, custom_permissions: list[str] | None = None) -> set[str]:
    permissions = set(ROLE_PERMISSIONS.get(role, set()))
    permissions.update(custom_permissions or [])
    return permissions


def has_permission(role: str, custom_permissions: list[str] | None, required: str) -> bool:
    permissions = effective_permissions(role, custom_permissions)
    return "*" in permissions or required in permissions
