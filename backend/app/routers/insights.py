import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..db import get_session
from ..services import analytics

router = APIRouter(prefix="/insights", tags=["insights"])


def get_db():
    with get_session() as session:
        yield session


@router.get("/recommendations")
def recommendations(account_id: str = Query(...), db: Session = Depends(get_db)):
    account = db.get(models.TikTokAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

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
                "title": video.title,
                "duration": video.duration,
                "create_time": video.create_time,
                "view_count": latest_stat.view_count,
                "engagement_rate": metrics.engagement_rate or 0,
                "hook_rate": metrics.hook_rate,
                "share_count": latest_stat.share_count,
                "hashtags": video.hashtag_list.split(",") if video.hashtag_list else [],
            }
        )

    df = pd.DataFrame(rows)
    recs = analytics.recommendation_engine(df)
    return {"recommendations": recs}
