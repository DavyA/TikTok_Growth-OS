import os
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import get_settings
from ..db import get_session
from ..services import analytics

router = APIRouter(prefix="/export", tags=["export"])
settings = get_settings()


def get_db():
    with get_session() as session:
        yield session


def _ensure_export_dir() -> Path:
    path = Path(settings.export_bucket_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


@router.post("/smart")
def smart_export(
    account_id: str = Query(...), export_type: str = Query("csv"), filters: schemas.ExportFilter = schemas.ExportFilter(), db: Session = Depends(get_db)
):
    videos = db.query(models.Video).filter(models.Video.account_id == account_id).all()
    rows = []
    for video in videos:
        for stat in video.daily_stats:
            metrics = analytics.derive_metrics(
                schemas.VideoStats(
                    date_recorded=stat.date_recorded,
                    view_count=stat.view_count,
                    like_count=stat.like_count,
                    comment_count=stat.comment_count,
                    share_count=stat.share_count,
                    save_count=stat.save_count,
                )
            )
            rows.append(
                {
                    "video_id": video.video_id,
                    "title": video.title,
                    "create_time": video.create_time,
                    "duration": video.duration,
                    "cover_url": video.cover_url,
                    "hashtags": video.hashtag_list,
                    "date_recorded": stat.date_recorded,
                    "view_count": stat.view_count,
                    "like_count": stat.like_count,
                    "comment_count": stat.comment_count,
                    "share_count": stat.share_count,
                    "save_count": stat.save_count,
                    "hook_rate": metrics.hook_rate,
                    "engagement_rate": metrics.engagement_rate,
                    "virality_coefficient": metrics.virality_coefficient,
                }
            )
    if not rows:
        raise HTTPException(status_code=404, detail="No data to export")
    df = pd.DataFrame(rows)

    df = df[df["view_count"] >= filters.viral_view_threshold] if filters.viral_view_threshold else df
    if filters.start_date:
        df = df[df["date_recorded"] >= filters.start_date]
    if filters.end_date:
        df = df[df["date_recorded"] <= filters.end_date]

    export_dir = _ensure_export_dir()
    filename = export_dir / f"export_{account_id}.{export_type}"
    if export_type == "xlsx":
        df.to_excel(filename, index=False)
    else:
        df.to_csv(filename, index=False)
    return {"path": str(filename), "rows": len(df.index)}
