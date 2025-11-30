import datetime as dt
from typing import List

from sqlalchemy.orm import Session

from app import models
from app.db import SessionLocal
from app.services import tiktok_client
from celery_app import celery


def _get_session() -> Session:
    return SessionLocal()


@celery.task(name="app.tasks.historical_fetch")
def historical_fetch(account_id: str, limit: int = 50):
    with _get_session() as db:
        account = db.get(models.TikTokAccount, account_id)
        if not account:
            return f"account {account_id} not found"
        cursor = 0
        fetched = 0
        while fetched < limit:
            data = tiktok_client.fetch_videos(account.access_token, cursor=cursor, limit=min(20, limit - fetched))
            videos = data.get("videos", [])
            if not videos:
                break
            for raw in videos:
                _upsert_video(db, account, raw)
            db.commit()
            fetched += len(videos)
            cursor = data.get("cursor", 0) + len(videos)
            if not data.get("has_more"):
                break
    return "done"


@celery.task(name="app.tasks.incremental_sync")
def incremental_sync():
    with _get_session() as db:
        accounts = db.query(models.TikTokAccount).all()
        for account in accounts:
            videos = db.query(models.Video).filter(models.Video.account_id == account.id).all()
            video_ids = [v.video_id for v in videos]
            for chunk in _chunks(video_ids, 20):
                details = tiktok_client.fetch_video_details(account.access_token, chunk)
                for detail in details.get("videos", []):
                    _upsert_stats(db, detail)
            db.commit()
    return "ok"


def _chunks(items: List[str], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def _upsert_video(db: Session, account: models.TikTokAccount, raw: dict):
    video = db.get(models.Video, raw["id"])
    if not video:
        video = models.Video(
            video_id=raw["id"],
            account_id=account.id,
            title=raw.get("title"),
            create_time=dt.datetime.fromtimestamp(raw.get("create_time", dt.datetime.utcnow().timestamp())),
            duration=raw.get("duration"),
            cover_url=raw.get("cover_url"),
            hashtag_list=",".join(raw.get("hashtags", [])),
        )
        db.add(video)
    _upsert_stats(db, raw)


def _upsert_stats(db: Session, raw: dict):
    video_id = raw.get("id") or raw.get("video_id")
    if not video_id:
        return
    today = dt.date.today()
    stats = raw.get("stats", {})
    existing = (
        db.query(models.DailyStat)
        .filter(models.DailyStat.video_id == video_id, models.DailyStat.date_recorded == today)
        .one_or_none()
    )
    if existing:
        existing.view_count = stats.get("views", existing.view_count)
        existing.like_count = stats.get("likes", existing.like_count)
        existing.comment_count = stats.get("comments", existing.comment_count)
        existing.share_count = stats.get("shares", existing.share_count)
        existing.save_count = stats.get("saves", existing.save_count)
        return
    daily = models.DailyStat(
        video_id=video_id,
        date_recorded=today,
        view_count=stats.get("views", 0),
        like_count=stats.get("likes", 0),
        comment_count=stats.get("comments", 0),
        share_count=stats.get("shares", 0),
        save_count=stats.get("saves", 0),
    )
    db.add(daily)
