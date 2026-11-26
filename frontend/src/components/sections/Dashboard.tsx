import { Flame, Trophy } from 'lucide-react';
import { useAchievements, useStats } from '../../api/hooks';
import { AnimatedNumber } from './AnimatedNumber';
import { Heatmap } from './Heatmap';
import { SectionState } from '../ui/SectionState';
import type { Stats } from '../../api/types';

export function Dashboard(): React.JSX.Element {
  const stats        = useStats();
  const achievements = useAchievements();

  return (
    <section id="highlights" className="section">
      <div className="container">
        {/* section label */}
        <div className="section-label">// 01 &nbsp;dashboard</div>
        <h2 style={{ marginBottom: '32px' }}>Activity &amp; achievements</h2>

        {/* ── metrics panel ── */}
        <SectionState query={stats} skeletons={1}>
          {(data: Stats) => (
            <div className="dashboard-panel">
              <div className="dashboard-topbar">
                <span className="dashboard-topbar-title">system_metrics.sh</span>
                <div className="dashboard-live">
                  <span
                    className="status-dot live"
                    style={{ width: '6px', height: '6px' }}
                  />
                  live
                </div>
              </div>

              <div className="metrics-row">
                <div className="metric-cell">
                  <span className="metric-label">projects</span>
                  <span className="metric-value">
                    <AnimatedNumber value={data.projects_count} />
                  </span>
                  <span className="metric-icon">shipped</span>
                </div>

                <div className="metric-cell">
                  <span className="metric-label">active days</span>
                  <span className="metric-value">
                    <AnimatedNumber value={data.total_active_days} />
                  </span>
                  <span className="metric-icon">logged</span>
                </div>

                <div className="metric-cell">
                  <span className="metric-label">current streak</span>
                  <span className="metric-value">
                    <AnimatedNumber value={data.current_streak} />
                    <span className="metric-unit">days</span>
                  </span>
                  <span className="metric-icon">
                    <Flame size={12} />
                    &nbsp;ongoing
                  </span>
                </div>

                <div className="metric-cell">
                  <span className="metric-label">best streak</span>
                  <span className="metric-value">
                    <AnimatedNumber value={data.longest_streak} />
                    <span className="metric-unit">days</span>
                  </span>
                  <span className="metric-icon green">
                    <Trophy size={12} />
                    &nbsp;personal best
                  </span>
                </div>
              </div>
            </div>
          )}
        </SectionState>

        {/* ── heatmap ── */}
        <Heatmap />

        {/* ── achievements log ── */}
        <SectionState query={achievements} skeletons={1}>
          {(items) => {
            const featured = items.filter((i) => i.is_featured).slice(0, 6);
            if (!featured.length) return <></>;

            return (
              <div className="achievements-log">
                <div className="log-header">
                  cat achievements.log
                </div>

                <div className="achievement-grid">
                  {featured.map((item) => {
                    const card = (
                      <article className="card achievement-card" key={item.id}>
                        <span className="ach-category">{item.category}</span>
                        <h3>{item.title}</h3>
                        {item.date && (
                          <time dateTime={item.date}>
                            {new Intl.DateTimeFormat('en', {
                              month: 'short', year: 'numeric',
                            }).format(new Date(item.date))}
                          </time>
                        )}
                        {item.description && <p>{item.description}</p>}
                      </article>
                    );

                    return item.link_url ? (
                      <a
                        key={item.id}
                        href={item.link_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        style={{ display: 'contents' }}
                      >
                        {card}
                      </a>
                    ) : card;
                  })}
                </div>
              </div>
            );
          }}
        </SectionState>
      </div>
    </section>
  );
}
