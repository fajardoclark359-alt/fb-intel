import os
import requests
from typing import Optional, Dict, Any
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from jose import jwt

from . import crud, models
from .auth import create_access_token, SECRET_KEY, ALGORITHM

FACEBOOK_APP_ID = os.getenv("FACEBOOK_APP_ID", "")
FACEBOOK_APP_SECRET = os.getenv("FACEBOOK_APP_SECRET", "")
FACEBOOK_REDIRECT_URI = os.getenv("FACEBOOK_REDIRECT_URI", "http://localhost:8000/auth/facebook/callback")
GRAPH_BASE = "https://graph.facebook.com/v18.0"


def get_facebook_login_url(state: str = "") -> str:
    """Generate Facebook OAuth authorization URL."""
    params = {
        "client_id": FACEBOOK_APP_ID,
        "redirect_uri": FACEBOOK_REDIRECT_URI,
        "scope": "pages_read_engagement,pages_show_list,public_profile,email",
        "auth_type": "rerequest",
        "display": "page",
        "state": state,
    }
    return f"https://www.facebook.com/v18.0/dialog/oauth?{urlencode(params)}"


def exchange_code_for_token(code: str) -> Dict[str, Any]:
    """Exchange OAuth authorization code for a short-lived user access token."""
    params = {
        "client_id": FACEBOOK_APP_ID,
        "client_secret": FACEBOOK_APP_SECRET,
        "redirect_uri": FACEBOOK_REDIRECT_URI,
        "code": code,
    }
    resp = requests.get(f"{GRAPH_BASE}/oauth/access_token", params=params, timeout=30)
    if not resp.ok:
        raise HTTPException(status_code=400, detail=f"Token exchange failed: {resp.text}")
    return resp.json()


def exchange_short_lived_token(short_lived_token: str) -> Dict[str, Any]:
    """Exchange short-lived token for long-lived user access token (60 days)."""
    params = {
        "grant_type": "fb_exchange_token",
        "client_id": FACEBOOK_APP_ID,
        "client_secret": FACEBOOK_APP_SECRET,
        "fb_exchange_token": short_lived_token,
    }
    resp = requests.get(f"{GRAPH_BASE}/oauth/access_token", params=params, timeout=30)
    if not resp.ok:
        raise HTTPException(status_code=400, detail=f"Token extension failed: {resp.text}")
    return resp.json()


def get_user_pages(user_access_token: str) -> list:
    """Get list of Pages the user manages with page access tokens."""
    resp = requests.get(
        f"{GRAPH_BASE}/me/accounts",
        params={
            "access_token": user_access_token,
            "fields": "id,name,access_token",
            "limit": 100,
        },
        timeout=30,
    )
    if not resp.ok:
        raise HTTPException(status_code=400, detail=f"Failed to fetch pages: {resp.text}")
    return resp.json().get("data", [])


def debug_token(input_token: str, access_token: str) -> Dict[str, Any]:
    """Debug a token to get expiration and permissions."""
    resp = requests.get(
        f"{GRAPH_BASE}/debug_token",
        params={
            "input_token": input_token,
            "access_token": access_token,
        },
        timeout=30,
    )
    if not resp.ok:
        return {}
    return resp.json().get("data", {})


def create_jwt_for_user(user: models.User) -> str:
    """Create a FB-Intel JWT for an authenticated user."""
    return create_access_token(data={"sub": user.email})