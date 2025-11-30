import datetime as dt
import logging
import urllib.parse
from typing import Dict, List, Optional

import requests

from ..config import get_settings


logger = logging.getLogger(__name__)
settings = get_settings()

BASE_URL = "https://open-api.tiktok.com"


def _headers(access_token: Optional[str] = None) -> Dict[str, str]:
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"
    return headers


def build_auth_url(state: str) -> str:
    query = urllib.parse.urlencode(
        {
            "client_key": settings.tiktok_client_key,
            "response_type": "code",
            "scope": "user.info.basic,video.list,video.upload",
            "redirect_uri": settings.tiktok_redirect_uri,
            "state": state,
        }
    )
    return f"{BASE_URL}/platform/oauth/connect/?{query}"


def exchange_code_for_token(code: str) -> Dict:
    payload = {
        "client_key": settings.tiktok_client_key,
        "client_secret": settings.tiktok_client_secret,
        "code": code,
        "grant_type": "authorization_code",
        "redirect_uri": settings.tiktok_redirect_uri,
    }
    response = requests.post(f"{BASE_URL}/oauth/access_token/", json=payload, timeout=10)
    response.raise_for_status()
    data = response.json()
    return data.get("data", {})


def refresh_token(refresh_token: str) -> Dict:
    payload = {
        "client_key": settings.tiktok_client_key,
        "client_secret": settings.tiktok_client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }
    response = requests.post(f"{BASE_URL}/oauth/refresh_token/", json=payload, timeout=10)
    response.raise_for_status()
    return response.json().get("data", {})


def fetch_user_info(access_token: str) -> Dict:
    params = {"fields": "open_id,display_name,avatar_url"}
    response = requests.get(f"{BASE_URL}/v2/user/info/", params=params, headers=_headers(access_token), timeout=10)
    response.raise_for_status()
    return response.json().get("data", {})


def fetch_videos(access_token: str, cursor: int = 0, limit: int = 20) -> Dict:
    params = {"cursor": cursor, "max_count": limit}
    response = requests.get(f"{BASE_URL}/v2/video/list/", params=params, headers=_headers(access_token), timeout=10)
    response.raise_for_status()
    return response.json().get("data", {})


def fetch_video_details(access_token: str, video_ids: List[str]) -> Dict:
    payload = {"video_ids": video_ids}
    response = requests.post(
        f"{BASE_URL}/v2/video/query/", headers=_headers(access_token), json=payload, timeout=10
    )
    response.raise_for_status()
    return response.json().get("data", {})


def parse_token_payload(payload: Dict) -> Dict:
    expires_in = payload.get("expires_in", 0)
    refresh_expires_in = payload.get("refresh_expires_in", 0)
    now = dt.datetime.utcnow()
    return {
        "access_token": payload.get("access_token"),
        "refresh_token": payload.get("refresh_token"),
        "token_expires_at": now + dt.timedelta(seconds=expires_in),
        "refresh_expires_at": now + dt.timedelta(seconds=refresh_expires_in),
    }
