import { useEffect, useMemo, useState } from "react";
import { ScatterChart, Scatter, XAxis, YAxis, ZAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, Cell } from "recharts";
import styles from "../styles/Home.module.css";
import { fetchRecommendations, fetchVideos } from "../lib/api";

type VideoRow = {
  id: string;
  title: string;
  views: number;
  engagementRate: number;
  hookRate: number;
  shares: number;
  date: string;
};

type ApiVideo = {
  video: {
    video_id: string;
    title?: string;
    create_time?: string;
    duration?: number;
    cover_url?: string;
    hashtags?: string[];
  };
  stats: {
    view_count: number;
    like_count: number;
    comment_count: number;
    share_count: number;
    save_count: number;
    date_recorded?: string;
  };
  metrics: {
    engagement_rate?: number;
    hook_rate?: number;
    virality_coefficient?: number;
    velocity_24h?: number | null;
  };
};

const mockVideos: VideoRow[] = [
  { id: "v1", title: "Summer Fit Check", views: 32000, engagementRate: 8.2, hookRate: 71, shares: 560, date: "2024-05-03" },
  { id: "v2", title: "Before/After Edit", views: 22000, engagementRate: 6.4, hookRate: 69, shares: 430, date: "2024-05-07" },
  { id: "v3", title: "Street Interview", views: 12500, engagementRate: 5.1, hookRate: 63, shares: 190, date: "2024-05-09" },
  { id: "v4", title: "15s Recipe", views: 40200, engagementRate: 9.3, hookRate: 74, shares: 720, date: "2024-05-12" },
];

const mockRecommendations = [
  "Videos between 12s and 15s perform 40% better than longer posts.",
  "Hooks above 70% correlate with a 1.8x share ratio.",
  "Posts on Thursday 8pm average +28% engagement vs weekday average.",
];

export default function Home() {
  const [videos, setVideos] = useState<VideoRow[]>(mockVideos);
  const [loading, setLoading] = useState(true);
  const [recommendations, setRecommendations] = useState<string[]>(mockRecommendations);
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    const load = async () => {
      try {
        const apiVideos: ApiVideo[] = await fetchVideos();
        if (apiVideos && apiVideos.length > 0) {
          const mapped: VideoRow[] = apiVideos.map((item) => ({
            id: item.video.video_id,
            title: item.video.title || "Untitled",
            views: item.stats.view_count || 0,
            engagementRate: item.metrics.engagement_rate || 0,
            hookRate: item.metrics.hook_rate || 0,
            shares: item.stats.share_count || 0,
            date: item.video.create_time || new Date().toISOString(),
          }));
          setVideos(mapped);
        }
        const recRes = await fetchRecommendations();
        if (recRes?.recommendations) {
          setRecommendations(recRes.recommendations);
        }
        setApiError(null);
      } catch (err: any) {
        setApiError(err?.message || "Failed to load API data");
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const totalViews = useMemo(() => videos.reduce((acc, row) => acc + row.views, 0), [videos]);
  const avgEr = useMemo(
    () => (videos.length ? videos.reduce((acc, row) => acc + row.engagementRate, 0) / videos.length : 0),
    [videos]
  );
  const bestHook = useMemo(
    () => videos.reduce((prev, curr) => (curr.hookRate > prev.hookRate ? curr : prev), videos[0]),
    [videos]
  );

  const heatmap = useMemo(() => {
    if (!videos || videos.length === 0) return [];
    const bucket: Record<string, { sum: number; count: number; hour: number }> = {};
    videos.forEach((v) => {
      const date = new Date(v.date);
      const label = date.toLocaleDateString("en-US", { weekday: "short" });
      const key = `${label}-${date.getHours()}`;
      if (!bucket[key]) bucket[key] = { sum: 0, count: 0, hour: date.getHours() };
      bucket[key].sum += v.engagementRate;
      bucket[key].count += 1;
    });
    return Object.entries(bucket).map(([key, value]) => ({
      label: key.split("-")[0],
      hour: value.hour,
      score: Number((value.sum / value.count).toFixed(1)),
    }));
  }, [videos]);

  const topPerformers = useMemo(() => videos.slice(0, 3), [videos]);

  return (
    <main className={styles.container}>
      <header className={styles.hero}>
        <div>
          <p className={styles.kicker}>TikTok Growth-OS</p>
          <h1>Actionable intelligence for every upload</h1>
          <p className={styles.subhead}>Track hook rate, engagement, and velocity to see why your videos climb.</p>
        </div>
        <button className={styles.cta}>Connect TikTok</button>
      </header>

      <section className={styles.metrics}>
        <MetricCard title="Total Views (Last 30d)" value={formatNumber(totalViews)} />
        <MetricCard title="Avg Engagement Rate" value={`${avgEr.toFixed(1)}%`} />
        <MetricCard title="Best Hook Rate" value={`${bestHook.hookRate}%`} detail={bestHook.title} />
        <MetricCard title="Top Share Ratio" value={`${bestHook.shares} shares`} detail="Shares drive virality" />
      </section>

      <section className={styles.grid}>
        <div className={styles.panel}>
          <header>
            <div>
              <p className={styles.kicker}>Performance Matrix</p>
              <h3>Views vs Engagement</h3>
            </div>
            {apiError && <p className={styles.dim}>Using mock data — {apiError}</p>}
            {loading && <p className={styles.dim}>Loading latest data...</p>}
          </header>
          <div className={styles.chart}>
            <ResponsiveContainer width="100%" height={280}>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="date" name="Date" />
                <YAxis dataKey="views" name="Views" />
                <ZAxis dataKey="engagementRate" range={[50, 400]} name="Engagement" />
                <Tooltip cursor={{ strokeDasharray: "3 3" }} formatter={(value, name) => [`${value}`, name]} />
                <Scatter data={videos} fill="#10b981" />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className={styles.panel}>
          <header>
            <div>
              <p className={styles.kicker}>Top Performers</p>
              <h3>Best 3 videos</h3>
            </div>
          </header>
          <div className={styles.table}>
            {topPerformers.map((video) => (
              <div key={video.id} className={styles.row}>
                <div>
                  <p className={styles.label}>{video.title}</p>
                  <p className={styles.dim}>Hook {video.hookRate}% · Shares {video.shares}</p>
                </div>
                <div className={styles.pill}>{video.engagementRate}% ER</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className={styles.grid}>
        <div className={styles.panel}>
          <header>
            <div>
              <p className={styles.kicker}>Best Time to Post</p>
              <h3>Heatmap (avg ER)</h3>
            </div>
          </header>
          <div className={styles.chart}>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={heatmap}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2937" />
                <XAxis dataKey="label" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="score">
                  {heatmap.map((entry, index) => (
                    <Cell key={`cell-${entry.label}-${index}`} fill="#f97316" />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
            <p className={styles.dim}>Use the heatmap to plan uploads with the highest average engagement.</p>
          </div>
        </div>

        <div className={styles.panel}>
          <header>
            <div>
              <p className={styles.kicker}>Recommendation Engine</p>
              <h3>Patterns spotted</h3>
            </div>
          </header>
          <ul className={styles.list}>
            {recommendations.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </div>
      </section>
    </main>
  );
}

function MetricCard({ title, value, detail }: { title: string; value: string; detail?: string }) {
  return (
    <div className={styles.card}>
      <p className={styles.kicker}>{title}</p>
      <h2>{value}</h2>
      {detail && <p className={styles.dim}>{detail}</p>}
    </div>
  );
}

function formatNumber(num: number): string {
  return new Intl.NumberFormat("en-US", { notation: "compact" }).format(num);
}
