import datetime as dt
from typing import List

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_session
from ..services import analytics, tiktok_client

router = APIRouter(prefix="/videos", tags=["videos"])


def get_db():
    with get_session() as session:
        yield session


@router.post("/sync")
def sync_videos(account_id: str = Query(...), limit: int = Query(50), db: Session = Depends(get_db)):
    account = db.get(models.TikTokAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    cursor = 0
    fetched = 0
    while fetched < limit:
        data = tiktok_client.fetch_videos(account.access_token, cursor=cursor, limit=min(20, limit - fetched))
        videos = data.get("videos", [])
        if not videos:
            break
        for raw in videos:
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
            # store today's stats
            today = dt.date.today()
            existing = (
                db.query(models.DailyStat)
                .filter(models.DailyStat.video_id == video.video_id, models.DailyStat.date_recorded == today)
                .one_or_none()
            )
            if not existing:
                daily = models.DailyStat(
                    video_id=video.video_id,
                    date_recorded=today,
                    view_count=raw.get("stats", {}).get("views", 0),
                    like_count=raw.get("stats", {}).get("likes", 0),
                    comment_count=raw.get("stats", {}).get("comments", 0),
                    share_count=raw.get("stats", {}).get("shares", 0),
                    save_count=raw.get("stats", {}).get("saves", 0),
                )
                db.add(daily)
        fetched += len(videos)
        cursor = data.get("cursor", 0) + len(videos)
        if not data.get("has_more"):
            break
    db.commit()
    return {"synced": fetched}


@router.get("/", response_model=List[schemas.VideoAnalytics])
def list_videos(account_id: str = Query(...), db: Session = Depends(get_db)):
    videos = db.query(models.Video).filter(models.Video.account_id == account_id).all()
    results: List[schemas.VideoAnalytics] = []
    for video in videos:
        latest_stat = (
            db.query(models.DailyStat)
            .filter(models.DailyStat.video_id == video.video_id)
            .order_by(models.DailyStat.date_recorded.desc())
            .first()
        )
        if not latest_stat:
            continue
        stats_schema = schemas.VideoStats(
            date_recorded=latest_stat.date_recorded,
            view_count=latest_stat.view_count,
            like_count=latest_stat.like_count,
            comment_count=latest_stat.comment_count,
            share_count=latest_stat.share_count,
            save_count=latest_stat.save_count,
        )
        metrics = analytics.derive_metrics(stats_schema)
        if metrics and metrics.velocity_24h is None:
            # optional velocity placeholder; will be set by background jobs
            metrics.velocity_24h = None
        results.append(
            schemas.VideoAnalytics(
                video=schemas.VideoBase(
                    video_id=video.video_id,
                    title=video.title,
                    create_time=video.create_time,
                    duration=video.duration,
                    cover_url=video.cover_url,
                    hashtags=video.hashtag_list.split(",") if video.hashtag_list else [],
                ),
                stats=stats_schema,
                metrics=metrics,
            )
        )
    return results


@router.get("/heatmap")
def heatmap(account_id: str = Query(...), db: Session = Depends(get_db)):
    videos = db.query(models.Video).filter(models.Video.account_id == account_id).all()
    rows = []
    for video in videos:
        latest_stat = (
            db.query(models.DailyStat)
            .filter(models.DailyStat.video_id == video.video_id)
            .order_by(models.DailyStat.date_recorded.desc())
            .first()
        )
        if not latest_stat or not video.create_time:
            continue
        stats_schema = schemas.VideoStats(
            date_recorded=latest_stat.date_recorded,
            view_count=latest_stat.view_count,
            like_count=latest_stat.like_count,
            comment_count=latest_stat.comment_count,
            share_count=latest_stat.share_count,
            save_count=latest_stat.save_count,
        )
        metrics = analytics.derive_metrics(stats_schema)
        rows.append(
            {
                "video_id": video.video_id,
                "create_time": video.create_time,
                "view_count": latest_stat.view_count,
                "engagement_rate": metrics.engagement_rate or 0,
                "hashtags": video.hashtag_list.split(",") if video.hashtag_list else [],
            }
        )
    df = pd.DataFrame(rows)
    pivot = analytics.best_time_to_post(df) if not df.empty else pd.DataFrame()
    return {"heatmap": pivot.to_dict()}


@router.get("/keywords")
def keyword_analysis(account_id: str = Query(...), db: Session = Depends(get_db)):
    videos = db.query(models.Video).filter(models.Video.account_id == account_id).all()
    rows = []
    for video in videos:
        latest_stat = (
            db.query(models.DailyStat)
            .filter(models.DailyStat.video_id == video.video_id)
            .order_by(models.DailyStat.date_recorded.desc())
            .first()
        )
        if not latest_stat:
            continue
        stats_schema = schemas.VideoStats(
            date_recorded=latest_stat.date_recorded,
            view_count=latest_stat.view_count,
            like_count=latest_stat.like_count,
            comment_count=latest_stat.comment_count,
            share_count=latest_stat.share_count,
            save_count=latest_stat.save_count,
        )
        metrics = analytics.derive_metrics(stats_schema)
        rows.append(
            {
                "video_id": video.video_id,
                "hashtags": video.hashtag_list.split(",") if video.hashtag_list else [],
                "view_count": latest_stat.view_count,
                "engagement_rate": metrics.engagement_rate or 0,
            }
        )
    df = pd.DataFrame(rows)
    performance = analytics.keyword_performance(df)
    return {"keywords": performance.to_dict(orient="records")}
