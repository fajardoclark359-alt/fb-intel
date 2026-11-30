from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime


# ---- User ----
class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str


class UserOut(UserBase):
    id: int
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class TokenData(BaseModel):
    email: Optional[str] = None


# ---- FB Page ----
class FBPageBase(BaseModel):
    fb_page_id: str
    page_name: str
    page_access_token: str
    token_expires_at: Optional[datetime] = None


class FBPageCreate(FBPageBase):
    pass


class FBPageOut(FBPageBase):
    id: int
    last_collected_at: Optional[datetime] = None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---- FB Post ----
class FBPostOut(BaseModel):
    id: int
    fb_post_id: str
    page_id: int
    page_name: Optional[str] = None
    message: Optional[str] = None
    created_time: Optional[datetime] = None
    like_count: int
    share_count: int
    comment_count: int
    reaction_count: int
    post_url: Optional[str] = None
    sentiment: str
    language: str
    collected_at: datetime

    class Config:
        from_attributes = True


class PostSearchParams(BaseModel):
    query: Optional[str] = None
    page_id: Optional[int] = None
    sentiment: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    limit: int = 50
    offset: int = 0


# ---- Saved Search ----
class SavedSearchBase(BaseModel):
    name: str
    query: Optional[str] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    pages: Optional[str] = None


class SavedSearchCreate(SavedSearchBase):
    pass


class SavedSearchOut(SavedSearchBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ---- Dashboard Stats ----
class DashboardStats(BaseModel):
    total_posts: int
    total_pages: int
    avg_engagement: float
    posts_today: int
    sentiment_breakdown: dict
    top_pages: List[dict]


# ---- Collection ----
class CollectionRequest(BaseModel):
    page_id: int


class CollectionResponse(BaseModel):
    status: str
    posts_collected: int
    message: str


# ---- Alert Schemas ----
class AlertBase(BaseModel):
    saved_search_id: int
    fb_post_id: str
    delivery_method: Optional[str] = None


class AlertOut(AlertBase):
    id: int
    sent_at: datetime

    class Config:
        from_attributes = True


# ---- Webhook Endpoint Schemas ----
class WebhookEndpointBase(BaseModel):
    url: str
    secret: Optional[str] = None


class WebhookEndpointCreate(WebhookEndpointBase):
    pass


class WebhookEndpointOut(WebhookEndpointBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True