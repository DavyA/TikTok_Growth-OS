import pandas as pd

from app.schemas import VideoStats
from app.services import analytics


def test_safe_div_and_derived_metrics():
    stats = VideoStats(
        date_recorded=pd.Timestamp("2024-05-01").date(),
        view_count=1000,
        like_count=50,
        comment_count=20,
        share_count=10,
        save_count=5,
    )
    metrics = analytics.derive_metrics(stats)
    assert metrics.engagement_rate == 8.5
    assert metrics.hook_rate is None
    assert metrics.virality_coefficient == 1.0


def test_recommendation_engine_surfaces_patterns():
    data = [
        {
            "video_id": "v1",
            "title": "Quick meal",
            "duration": 14,
            "create_time": pd.Timestamp("2024-05-02 20:00"),
            "view_count": 10_000,
            "engagement_rate": 10.0,
            "hook_rate": 60,
            "share_count": 100,
            "hashtags": ["food", "quick"],
        },
        {
            "video_id": "v2",
            "title": "Long vlog",
            "duration": 40,
            "create_time": pd.Timestamp("2024-05-03 10:00"),
            "view_count": 5_000,
            "engagement_rate": 4.0,
            "hook_rate": 55,
            "share_count": 30,
            "hashtags": ["travel"],
        },
        {
            "video_id": "v3",
            "title": "Tips",
            "duration": 20,
            "create_time": pd.Timestamp("2024-05-04 20:00"),
            "view_count": 6_000,
            "engagement_rate": 5.0,
            "hook_rate": 65,
            "share_count": 40,
            "hashtags": ["food"],
        },
        {
            "video_id": "v4",
            "title": "Viral snack",
            "duration": 12,
            "create_time": pd.Timestamp("2024-05-05 20:00"),
            "view_count": 8_000,
            "engagement_rate": 20.0,
            "hook_rate": 80,
            "share_count": 400,
            "hashtags": ["food"],
        },
    ]
    df = pd.DataFrame(data)
    recs = analytics.recommendation_engine(df)

    assert any("0-15s" in rec for rec in recs)
    assert any("20:00" in rec for rec in recs)
    assert any("Hashtag" in rec for rec in recs)
    assert any("hooks above 70%" in rec for rec in recs)


def test_best_time_to_post_builds_pivot():
    df = pd.DataFrame(
        {
            "video_id": ["v1", "v2"],
            "create_time": [pd.Timestamp("2024-05-01 12:00"), pd.Timestamp("2024-05-02 18:00")],
            "engagement_rate": [5.0, 7.0],
        }
    )
    pivot = analytics.best_time_to_post(df)
    assert 12 in pivot.columns and 18 in pivot.columns
    assert pivot.loc["Wednesday", 12] == 5.0
    assert pivot.loc["Thursday", 18] == 7.0
