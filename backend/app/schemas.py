import datetime as dt
from typing import List, Optional

from pydantic import BaseModel, Field


class AuthURLResponse(BaseModel):
    authorization_url: str


class TokenRefreshRequest(BaseModel):
    refresh_token: str


class TikTokUser(BaseModel):
    external_user_id: str
    display_name: Optional[str] = None
    avatar_url: Optional[str] = None


class VideoBase(BaseModel):
    video_id: str
    title: Optional[str] = None
    create_time: Optional[dt.datetime] = None
    duration: Optional[int] = None
    cover_url: Optional[str] = None
    hashtags: List[str] = Field(default_factory=list)


class VideoStats(BaseModel):
    date_recorded: Optional[dt.date] = None
    view_count: int
    like_count: int
    comment_count: int
    share_count: int
    save_count: int = 0
    three_sec_views: Optional[int] = None


class DerivedMetrics(BaseModel):
    hook_rate: Optional[float] = None
    engagement_rate: Optional[float] = None
    virality_coefficient: Optional[float] = None
    velocity_24h: Optional[float] = None


class VideoAnalytics(BaseModel):
    video: VideoBase
    stats: VideoStats
    metrics: DerivedMetrics


class ExportFilter(BaseModel):
    viral_view_threshold: int = 10_000
    start_date: Optional[dt.date] = None
    end_date: Optional[dt.date] = None
