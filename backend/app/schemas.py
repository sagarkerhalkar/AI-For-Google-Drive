from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class OrganizationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    organization_id: int
    email: EmailStr
    full_name: str
    role: str
    custom_permissions: list[str]
    personal_ai_profile: dict[str, Any] = {}
    is_active: bool
    must_change_password: bool
    last_login_at: datetime | None
    created_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=10, max_length=200)
    role: str = "user"
    custom_permissions: list[str] = []
    must_change_password: bool = True


class UserStatusUpdate(BaseModel):
    is_active: bool


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=10, max_length=200)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str
    new_password: str = Field(min_length=10, max_length=200)


class MessageResponse(BaseModel):
    message: str
    development_token: str | None = None


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    timestamp: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    organization_id: int
    actor_user_id: int | None
    action: str
    target_type: str | None
    target_id: str | None
    details: dict[str, Any]
    ip_address: str | None
    created_at: datetime


class GoogleStatus(BaseModel):
    connected: bool
    google_email: str | None = None
    scopes: list[str] = []
    updated_at: datetime | None = None
    consent_persisted: bool = False
    tracking_started_at: datetime | None = None
    last_synced_at: datetime | None = None


class AuthorizationUrlResponse(BaseModel):
    authorization_url: str


class DriveOwner(BaseModel):
    displayName: str | None = None
    emailAddress: str | None = None


class DriveSemanticMetadata(BaseModel):
    category: str = "Documents"
    subject: str | None = None
    topic: str | None = None
    subtopic: str | None = None
    language: str = "English"
    grade: str | None = None
    tags: list[str] = []


class DriveFile(BaseModel):
    id: str
    name: str
    mimeType: str
    createdTime: str | None = None
    modifiedTime: str | None = None
    webViewLink: str | None = None
    size: str | None = None
    shared: bool | None = None
    sharedWithMeTime: str | None = None
    driveId: str | None = None
    parents: list[str] = []
    owners: list[DriveOwner] = []
    sharingUser: DriveOwner | None = None
    lastModifyingUser: DriveOwner | None = None
    ownedByMe: bool | None = None
    trashed: bool | None = None
    explicitlyTrashed: bool | None = None
    aiMetadata: DriveSemanticMetadata | None = None


class DriveSearchResponse(BaseModel):
    files: list[DriveFile]
    next_page_token: str | None = None
    incomplete_search: bool = False
    search_strategy: Literal["name", "full_text"] = "name"
    sort_applied: bool = True


class DashboardSummary(BaseModel):
    organization_name: str
    total_users: int
    active_users: int
    google_connections: int
    audit_events: int
    tracked_drive_items: int = 0
    deletion_footprints: int = 0


class BrandingSettings(BaseModel):
    app_name: str = Field(default="Next Toppers AI Workspace", min_length=2, max_length=80)
    tagline: str = Field(default="Permission-aware Drive intelligence", max_length=180)
    logo_data_url: str | None = Field(default=None, max_length=800_000)
    accent_color: str = Field(default="#6d5dfc", pattern=r"^#[0-9A-Fa-f]{6}$")
    product_creator: str = Field(default="Sagar Kerhalkar", min_length=2, max_length=120)

    @field_validator("logo_data_url")
    @classmethod
    def validate_logo(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        allowed = (
            "data:image/png;base64,",
            "data:image/jpeg;base64,",
            "data:image/webp;base64,",
        )
        if not value.startswith(allowed):
            raise ValueError("Logo must be a PNG, JPEG, or WebP data URL")
        return value


class PersonalAIProfileUpdate(BaseModel):
    preferred_language: Literal["auto", "english", "hindi", "hinglish"] = "auto"
    role_title: str | None = Field(default=None, max_length=120)
    about_me: str | None = Field(default=None, max_length=4000)
    approved_facts: list[str] = Field(default_factory=list, max_length=50)


class AIChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class AICitation(BaseModel):
    file_id: str
    file_name: str
    location: str


class AIAction(BaseModel):
    type: Literal["none", "download", "scope_upgrade", "index_content"] = "none"
    label: str | None = None
    url: str | None = None
    format: str | None = None


class AIChatResponse(BaseModel):
    answer: str
    language: Literal["english", "hindi", "hinglish", "marathi", "sanskrit"]
    source: Literal[
        "universal",
        "user_profile",
        "product_attribution",
        "drive_metadata",
        "drive_content_pending",
    ]
    next_capability: str | None = None
    results: list[DriveFile] = Field(default_factory=list)
    total_matches: int | None = None
    suggestions: list[str] = Field(default_factory=list)
    data_freshness: str | None = None
    query_plan: dict[str, Any] = Field(default_factory=dict)
    citations: list[AICitation] = Field(default_factory=list)
    action: AIAction = Field(default_factory=AIAction)


class DriveLedgerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    file_id: str
    name: str | None
    mime_type: str | None
    owner_snapshot: list[dict]
    created_time: datetime | None
    modified_time: datetime | None
    status: str
    source: str
    restore_possible: bool | None
    first_seen_at: datetime
    last_seen_at: datetime
    removed_detected_at: datetime | None
    details: dict[str, Any]


class ChangeSyncResponse(BaseModel):
    initialized: bool
    processed_changes: int
    active_items: int
    trashed_items: int
    removed_or_inaccessible_items: int
    tracking_started_at: datetime | None
    last_synced_at: datetime | None


class ContentIndexStatus(BaseModel):
    indexed: int
    failed: int
    pending: int
    total_supported: int
    scope_upgrade_required: bool


class AnalyticsBucket(BaseModel):
    label: str
    count: int


class SmartAnalyticsSummary(BaseModel):
    categories: list[AnalyticsBucket] = Field(default_factory=list)
    subjects: list[AnalyticsBucket] = Field(default_factory=list)
    topics: list[AnalyticsBucket] = Field(default_factory=list)
    languages: list[AnalyticsBucket] = Field(default_factory=list)
    months: list[AnalyticsBucket] = Field(default_factory=list)
    indexed_files: int = 0
    metadata_files: int = 0
