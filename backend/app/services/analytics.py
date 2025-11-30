import datetime as dt
from typing import Dict, List, Optional

import pandas as pd

from ..schemas import DerivedMetrics, VideoStats


def safe_div(numerator: float, denominator: float) -> Optional[float]:
    if denominator in (0, None):
        return None
    return round((numerator / denominator) * 100, 2)


def derive_metrics(latest_stats: VideoStats) -> DerivedMetrics:
    hook_rate = None
    if latest_stats.three_sec_views is not None:
        hook_rate = safe_div(latest_stats.three_sec_views, latest_stats.view_count)

    engagement_rate = safe_div(
        latest_stats.like_count + latest_stats.comment_count + latest_stats.share_count + latest_stats.save_count,
        latest_stats.view_count,
    )
    virality_coefficient = safe_div(latest_stats.share_count, latest_stats.view_count)

    return DerivedMetrics(
        hook_rate=hook_rate,
        engagement_rate=engagement_rate,
        virality_coefficient=virality_coefficient,
    )


def velocity_last_24h(stat_rows: List[Dict]) -> Optional[float]:
    """Expect a list of dicts with view_count and timestamp keys."""
    if not stat_rows:
        return None
    df = pd.DataFrame(stat_rows)
    if "timestamp" not in df.columns:
        return None
    df = df.sort_values("timestamp")
    df["views_diff"] = df["view_count"].diff()
    last_day = df[df["timestamp"] >= (df["timestamp"].max() - pd.Timedelta(hours=24))]
    if last_day.empty:
        return None
    elapsed_hours = (last_day["timestamp"].max() - last_day["timestamp"].min()) / pd.Timedelta(hours=1)
    if elapsed_hours == 0:
        return None
    velocity = last_day["views_diff"].sum() / elapsed_hours
    return round(velocity, 2)


def best_time_to_post(stats: pd.DataFrame) -> pd.DataFrame:
    """Returns a pivot table for heatmap: index=day, columns=hour, values=avg ER."""
    if stats.empty:
        return stats
    stats = stats.copy()
    stats["hour"] = stats["create_time"].dt.hour
    stats["day_of_week"] = stats["create_time"].dt.day_name()
    pivot = (
        stats.pivot_table(
            values="engagement_rate",
            index="day_of_week",
            columns="hour",
            aggfunc="mean",
        )
        .fillna(0)
        .reindex(
            ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], axis=0, fill_value=0
        )
    )
    return pivot


def anomaly_detection(df: pd.DataFrame, column: str, multiplier: float = 2.0) -> pd.DataFrame:
    if df.empty or column not in df.columns:
        return pd.DataFrame()
    avg = df[column].mean()
    df["is_anomaly"] = df[column] >= multiplier * avg
    return df[df["is_anomaly"]]


def keyword_performance(df: pd.DataFrame) -> pd.DataFrame:
    """Explodes hashtags/keywords and correlates with views."""
    if df.empty or "hashtags" not in df.columns:
        return pd.DataFrame()
    exploded = df.explode("hashtags")
    grouped = (
        exploded.groupby("hashtags")
        .agg(
            avg_views=("view_count", "mean"),
            avg_engagement=("engagement_rate", "mean"),
            count=("video_id", "count"),
        )
        .sort_values(by="avg_views", ascending=False)
    )
    return grouped.reset_index()


def _duration_bucket(seconds: Optional[float]) -> Optional[str]:
    if seconds is None:
        return None
    try:
        sec = float(seconds)
    except (TypeError, ValueError):
        return None
    if sec < 15:
        return "0-15s"
    if sec < 30:
        return "15-30s"
    if sec < 60:
        return "30-60s"
    return "60s+"


def recommendation_engine(df: pd.DataFrame) -> List[str]:
    """Generate human-readable suggestions based on engagement patterns."""
    if df.empty:
        return []
    suggestions: List[str] = []
    working = df.copy()

    baseline_er = working["engagement_rate"].mean() if "engagement_rate" in working.columns else None

    if "duration" in working.columns and "engagement_rate" in working.columns:
        working["duration_bucket"] = working["duration"].apply(_duration_bucket)
        bucket_stats = working.groupby("duration_bucket")["engagement_rate"].mean().dropna()
        if not bucket_stats.empty and baseline_er:
            best_bucket = bucket_stats.idxmax()
            best_value = bucket_stats.max()
            lift = ((best_value / baseline_er) - 1) * 100 if baseline_er else 0
            if lift >= 10:
                suggestions.append(
                    f"Videos around {best_bucket} deliver {best_value:.1f}% ER (~{lift:.0f}% lift vs. your baseline). Double down on that length."
                )

    if "create_time" in working.columns and "engagement_rate" in working.columns:
        working["create_time"] = pd.to_datetime(working["create_time"])
        pivot = best_time_to_post(working)
        if not pivot.empty and baseline_er:
            stacked = pivot.stack()
            best_slot = stacked.idxmax()
            best_value = stacked.max()
            if baseline_er and best_value >= baseline_er * 1.05:
                day, hour = best_slot
                suggestions.append(
                    f"Posts on {day} at {int(hour):02d}:00 average {best_value:.1f}% ER (baseline {baseline_er:.1f}%). Schedule more drops in this window."
                )

    if "engagement_rate" in working.columns:
        anomalies = anomaly_detection(working, "engagement_rate", multiplier=2.0)
        if not anomalies.empty:
            top = anomalies.sort_values("engagement_rate", ascending=False).iloc[0]
            factor = top["engagement_rate"] / baseline_er if baseline_er else 2
            suggestions.append(
                f"Video {top.get('video_id', '')} is an outlier at {top['engagement_rate']:.1f}% ER (~{factor:.1f}x baseline). Study its hook, pacing, and hashtags."
            )

    if "hashtags" in working.columns and "engagement_rate" in working.columns and "view_count" in working.columns:
        keyword_df = keyword_performance(working)
        keyword_df = keyword_df[keyword_df["count"] >= 2] if not keyword_df.empty else keyword_df
        if not keyword_df.empty:
            top = keyword_df.iloc[0]
            suggestions.append(
                f"Hashtag #{top['hashtags']} drives ~{int(top['avg_views']):,} views and {top['avg_engagement']:.1f}% ER on average. Use it in upcoming posts."
            )

    if {"hook_rate", "share_count", "view_count"}.issubset(working.columns):
        working["share_ratio"] = working.apply(
            lambda row: safe_div(row.get("share_count", 0), row.get("view_count", 0)) or 0, axis=1
        )
        high_hook = working[working["hook_rate"].notnull() & (working["hook_rate"] >= 70)]
        if not high_hook.empty:
            avg_share_ratio = working["share_ratio"].mean() if "share_ratio" in working.columns else 0
            hook_share_ratio = high_hook["share_ratio"].mean()
            if avg_share_ratio and hook_share_ratio >= avg_share_ratio * 1.1:
                suggestions.append(
                    f"Clips with hooks above 70% see a {hook_share_ratio:.2f}% share ratio (vs {avg_share_ratio:.2f}%). Keep strong openings in your scripts."
                )

    return suggestions
