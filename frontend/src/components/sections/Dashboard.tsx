import { ExternalLink, FileText, Trophy } from 'lucide-react';
import { useState } from 'react';
import { isPdf } from '../../lib/media';
import { MediaModal, type MediaItem } from '../ui/MediaModal';
import { useAchievements, useStats } from '../../api/hooks';
import { realText } from '../../lib/placeholder';
import { AnimatedNumber } from './AnimatedNumber';
import { ActivityPanel } from './ActivityPanel';
import { SectionState } from '../ui/SectionState';
import type { Stats } from '../../api/types';
import { SectionLabel } from '../../lib/sections';

function Metrics({ data }: { data: Stats }): React.JSX.Element {
  return (
    <div className="dashboard-panel">
      <div className="dashboard-topbar">
        <span className="dashboard-topbar-title">system_metrics.sh</span>
      </div>
      <div className="metrics-row">
        <div className="metric-cell">
          <span className="metric-label">projects</span>
          <span className="metric-value"><AnimatedNumber value={data.projects_count} /></span>
          <span className="metric-icon">built</span>
        </div>
        <div className="metric-cell">
          <span className="metric-label">achievements</span>
          <span className="metric-value"><AnimatedNumber value={data.achievements_count} /></span>
          <span className="metric-icon green"><Trophy size={12} />&nbsp;earned</span>
        </div>
        <div className="metric-cell">
          <span className="metric-label">certifications</span>
          <span className="metric-value"><AnimatedNumber value={data.certifications_count} /></span>
          <span className="metric-icon">listed</span>
        </div>
      </div>
    </div>
  );
}
export function Dashboard(): React.JSX.Element {
  const stats        = useStats();
  const achievements = useAchievements();
  const [viewing, setViewing] = useState<MediaItem | null>(null);

  return (
    <section id="highlights" className="section">
      <div className="container">
        <SectionLabel id="highlights" />
        <h2 style={{ marginBottom: '32px' }}>Activity &amp; achievements</h2>

        <SectionState query={stats} skeletons={1}>
          {(data: Stats) => <Metrics data={data} />}
        </SectionState>

        <ActivityPanel source="github" />
        <ActivityPanel source="leetcode" />

        <SectionState query={achievements} skeletons={1}>
          {(items) => {
            const featured = items.filter((i) => i.is_featured).slice(0, 6);
            if (!featured.length) return <></>;

            return (
              <div className="achievements-log">
                <div className="log-header">cat achievements.log</div>

                <div className="achievement-grid">
                  {featured.map((item) => (
                    <article className="card achievement-card" key={item.id}>
                      {item.image_path && (
                        <button
                          type="button"
                          className={`ach-proof${isPdf(item.image_path) ? ' ach-proof-pdf' : ''}`}
                          onClick={() => setViewing({ src: item.image_path as string, title: item.title })}
                          aria-label={`View certificate: ${item.title}`}
                        >
                          {isPdf(item.image_path)
                            ? <><FileText size={26} aria-hidden="true" /><span>certificate.pdf</span></>
                            : <img src={item.image_path} alt="" loading="lazy" />}
                        </button>
                      )}
                      <span className="ach-category">{item.category}</span>
                      <h3>{item.title}</h3>
                      {item.date && (
                        <time dateTime={item.date}>
                          {new Intl.DateTimeFormat('en', { month: 'short', year: 'numeric' }).format(new Date(item.date))}
                        </time>
                      )}
                      {realText(item.description) && <p>{item.description}</p>}
                      {item.link_url && (
                        <a className="cert-link ach-link" href={item.link_url} target="_blank" rel="noopener noreferrer" aria-label={`View ${item.title}`}>
                          <ExternalLink size={12} aria-hidden="true" /> view
                        </a>
                      )}
                    </article>
                  ))}
                </div>
              </div>
            );
          }}
        </SectionState>
      </div>
      <MediaModal item={viewing} onClose={() => setViewing(null)} />
    </section>
  );
}
