import datetime as dt
import uuid
from typing import Optional

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from .db import Base


class TikTokAccount(Base):
    __tablename__ = "tiktok_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_user_id = Column(String, unique=True, index=True)
    display_name = Column(String)
    avatar_url = Column(String)
    access_token = Column(String)
    refresh_token = Column(String)
    token_expires_at = Column(DateTime)
    refresh_expires_at = Column(DateTime)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
    updated_at = Column(DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow)

    videos = relationship("Video", back_populates="owner")


class Video(Base):
    __tablename__ = "videos"

    video_id = Column(String, primary_key=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("tiktok_accounts.id"), index=True)
    title = Column(String)
    create_time = Column(DateTime)
    duration = Column(Integer)
    cover_url = Column(String)
    hashtag_list = Column(String)  # comma separated for now

    owner = relationship("TikTokAccount", back_populates="videos")
    daily_stats = relationship("DailyStat", back_populates="video", cascade="all, delete-orphan")


class DailyStat(Base):
    __tablename__ = "daily_stats"
    __table_args__ = (UniqueConstraint("video_id", "date_recorded", name="video_date_unique"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    video_id = Column(String, ForeignKey("videos.video_id"), index=True)
    date_recorded = Column(Date, default=dt.date.today)
    view_count = Column(Integer, default=0)
    like_count = Column(Integer, default=0)
    comment_count = Column(Integer, default=0)
    share_count = Column(Integer, default=0)
    save_count = Column(Integer, default=0)

    video = relationship("Video", back_populates="daily_stats")
