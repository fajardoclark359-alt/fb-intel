import requests
import time
import json
from typing import Optional, List, Dict, Any
from datetime import datetime
from . import crud, models
from .schemas import FBPostOut
from sqlalchemy.orm import Session


GRAPH_BASE = "https://graph.facebook.com/v18.0"

MAX_COLLECTION_RETRIES = 5
BASE_BACKOFF_SECONDS = 2
MAX_BACKOFF_SECONDS = 60

# Proactive slow-down threshold: when Facebook's reported call_count reaches
# this percent of the hourly limit, we insert a small delay between requests.
RATE_LIMIT_CALL_PCT_THRESHOLD = 70
RATE_LIMIT_PROACTIVE_DELAY_SECONDS = 1.0


class FacebookAPIError(Exception):
    """Base exception for Facebook Graph API errors."""


class TokenError(FacebookAPIError):
    """Raised when the access token is invalid, expired, or lacks permissions."""


class RateLimitError(FacebookAPIError):
    """Raised when the Graph API rate limit is hit and retries are exhausted."""


class RateLimiter:
    """Tracks Graph API usage from response headers and proactively slows down.

    Facebook returns X-App-Usage / X-Page-Usage headers like:
        {"call_count":10,"total_cputime":5,"total_time":10}
    When call_count approaches the hourly limit we insert delays to avoid
    hard rate-limit errors (HTTP 429).
    """

    def __init__(self) -> None:
        self.last_app_usage: Optional[Dict[str, Any]] = None
        self.last_page_usage: Optional[Dict[str, Any]] = None

    def update_from_headers(self, headers: Dict[str, str]) -> None:
        """Parse and store usage headers from a Graph API response."""
        for header, attr in (("X-App-Usage", "last_app_usage"),
                             ("X-Page-Usage", "last_page_usage")):
            raw = headers.get(header)
            if not raw:
                continue
            try:
                usage = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(usage, dict):
                setattr(self, attr, usage)

    def should_throttle(self) -> bool:
        """Return True if usage is high enough to warrant a proactive delay."""
        for usage in (self.last_app_usage, self.last_page_usage):
            if not usage:
                continue
            call_count = usage.get("call_count", 0)
            try:
                call_count = float(call_count)
            except (TypeError, ValueError):
                continue
            # Facebook's documented per-app hourly call limit is 200.
            if call_count >= RATE_LIMIT_CALL_PCT_THRESHOLD:
                return True
        return False

    def throttle(self) -> None:
        """Sleep briefly if usage is approaching the limit."""
        if self.should_throttle():
            time.sleep(RATE_LIMIT_PROACTIVE_DELAY_SECONDS)


_rate_limiter = RateLimiter()


def analyze_sentiment(text: Optional[str]) -> str:
    if not text:
        return "neutral"
    try:
        from textblob import TextBlob
        polarity = TextBlob(text).sentiment.polarity
        if polarity > 0.1:
            return "positive"
        elif polarity < -0.1:
            return "negative"
        return "neutral"
    except Exception:
        return "neutral"


def detect_language(text: Optional[str]) -> str:
    if not text:
        return "en"
    # Simple heuristic: keep as en; could integrate langdetect later
    return "en"


def _sleep_with_backoff(retry_number: int) -> None:
    """Sleep using exponential backoff for network/transient errors."""
    backoff = BASE_BACKOFF_SECONDS * (2 ** (retry_number - 1))
    time.sleep(min(backoff, MAX_BACKOFF_SECONDS))


def _retry_after_seconds(resp: requests.Response, retry_number: int) -> float:
    """Determine how long to wait before retrying a rate-limited request."""
    retry_after = resp.headers.get("Retry-After")
    if retry_after:
        try:
            return float(retry_after)
        except ValueError:
            pass
    return BASE_BACKOFF_SECONDS * (2 ** (retry_number - 1))


def fetch_page_posts(access_token: str, page_id: str, since: Optional[str] = None, until: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Fetch posts from a Facebook Page via Graph API.
    Returns a list of post dicts with normalized fields.
    """
    url = f"{GRAPH_BASE}/{page_id}/posts"
    params = {
        "access_token": access_token,
        "fields": "id,message,created_time,reactions.summary(true).limit(0),shares,comments.summary(true).limit(0),permalink_url",
        "limit": 100,
    }
    if since:
        params["since"] = since
    if until:
        params["until"] = until

    all_posts = []
    next_url = url
    next_params = params

    while next_url:
        # Proactively throttle if we are approaching the rate limit.
        _rate_limiter.throttle()

        retries = 0
        while True:
            try:
                if next_url == url:
                    resp = requests.get(next_url, params=next_params, timeout=30)
                else:
                    resp = requests.get(next_url, timeout=30)
            except requests.RequestException as e:
                retries += 1
                if retries > MAX_COLLECTION_RETRIES:
                    raise FacebookAPIError(f"Graph API request failed: {str(e)}")
                _sleep_with_backoff(retries)
                continue

            # Track usage from response headers for proactive throttling.
            _rate_limiter.update_from_headers(dict(resp.headers))

            # Rate limit or transient server error -> back off and retry
            if resp.status_code in (429, 500, 502, 503, 504):
                retries += 1
                if retries > MAX_COLLECTION_RETRIES:
                    raise RateLimitError(
                        f"Graph API rate limit hit (HTTP {resp.status_code}) after "
                        f"{MAX_COLLECTION_RETRIES} retries"
                    )
                wait = _retry_after_seconds(resp, retries)
                time.sleep(min(wait, MAX_BACKOFF_SECONDS))
                continue

            # Auth problems are not fixed by retrying
            if resp.status_code == 401:
                raise TokenError("Facebook access token is invalid or expired")
            if resp.status_code == 403:
                raise TokenError("Facebook access token lacks required permissions")

            try:
                resp.raise_for_status()
            except requests.RequestException as e:
                raise FacebookAPIError(f"Graph API error: {str(e)}") from e
            data = resp.json()
            break

        for post in data.get("data", []):
            reactions = post.get("reactions", {}).get("summary", {}).get("total_count", 0)
            shares = post.get("shares", {}).get("count", 0)
            comments = post.get("comments", {}).get("summary", {}).get("total_count", 0)

            all_posts.append({
                "fb_post_id": post.get("id"),
                "message": post.get("message"),
                "created_time": post.get("created_time"),
                "like_count": reactions,  # reactions total used as like proxy
                "share_count": shares,
                "comment_count": comments,
                "reaction_count": reactions,
                "post_url": post.get("permalink_url"),
                "sentiment": analyze_sentiment(post.get("message")),
                "language": detect_language(post.get("message")),
                "raw_json": str(post),
            })

        paging = data.get("paging", {})
        next_url = paging.get("next")
        next_params = None  # next URL already contains params

    return all_posts


def collect_posts_for_page(db: Session, page: models.FBPage) -> int:
    """
    Collect new posts for a single FBPage. Returns number of new posts collected.
    """
    since = None
    if page.last_collected_at:
        since = page.last_collected_at.strftime("%Y-%m-%d")

    posts = fetch_page_posts(page.page_access_token, page.fb_page_id, since=since)

    new_count = 0
    for p in posts:
        _, created = crud.create_post(db, page.id, p)
        if created:
            new_count += 1

    # update last collected timestamp
    page.last_collected_at = datetime.utcnow()
    db.commit()

    return new_count