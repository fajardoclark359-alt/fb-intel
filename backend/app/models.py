from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)
    role = Column(String(50), default="analyst")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    pages = relationship("FBPage", back_populates="owner", cascade="all, delete-orphan")
    saved_searches = relationship("SavedSearch", back_populates="owner", cascade="all, delete-orphan")
    exports = relationship("ExportJob", back_populates="owner", cascade="all, delete-orphan")


class FBPage(Base):
    __tablename__ = "fb_pages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    fb_page_id = Column(String(100), nullable=False, index=True)
    page_name = Column(String(255), nullable=False)
    page_access_token = Column(Text, nullable=False)
    token_expires_at = Column(DateTime(timezone=True), nullable=True)
    last_collected_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="pages")
    posts = relationship("FBPost", back_populates="page", cascade="all, delete-orphan")


class FBPost(Base):
    __tablename__ = "fb_posts"

    id = Column(Integer, primary_key=True, index=True)
    fb_post_id = Column(String(100), nullable=False, index=True)
    page_id = Column(Integer, ForeignKey("fb_pages.id"), nullable=False)
    message = Column(Text, nullable=True)
    created_time = Column(DateTime(timezone=True), nullable=True, index=True)
    like_count = Column(Integer, default=0)
    share_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    reaction_count = Column(Integer, default=0)
    post_url = Column(String(500), nullable=True)
    sentiment = Column(String(20), default="neutral")
    language = Column(String(10), default="en")
    raw_json = Column(Text, nullable=True)
    collected_at = Column(DateTime(timezone=True), server_default=func.now())

    page = relationship("FBPage", back_populates="posts")


class SavedSearch(Base):
    __tablename__ = "saved_searches"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    query = Column(Text, nullable=True)
    date_from = Column(DateTime(timezone=True), nullable=True)
    date_to = Column(DateTime(timezone=True), nullable=True)
    pages = Column(Text, nullable=True)  # comma-separated page IDs
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="saved_searches")


class ExportJob(Base):
    __tablename__ = "export_jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    format = Column(String(20), nullable=False)  # csv, pdf, xlsx
    status = Column(String(20), default="pending")
    file_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="exports")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    saved_search_id = Column(Integer, ForeignKey("saved_searches.id"), nullable=False)
    fb_post_id = Column(String(100), nullable=False, index=True)
    delivery_method = Column(String(20), nullable=True)  # webhook, email
    sent_at = Column(DateTime(timezone=True), server_default=func.now())

    saved_search = relationship("SavedSearch")


class WebhookEndpoint(Base):
    __tablename__ = "webhook_endpoints"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    url = Column(String(500), nullable=False)
    secret = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User")