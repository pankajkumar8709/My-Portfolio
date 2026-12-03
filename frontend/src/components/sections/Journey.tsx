import { ExternalLink, FileText } from 'lucide-react';
import { useState } from 'react';
import { MediaModal, type MediaItem } from '../ui/MediaModal';
import { realText } from '../../lib/placeholder';
import { useCertifications, useEducation } from '../../api/hooks';
import { SectionState } from '../ui/SectionState';
import { SectionLabel } from '../../lib/sections';

export function Journey(): React.JSX.Element {
  const education      = useEducation();
  const certifications = useCertifications();
  const [viewing, setViewing] = useState<MediaItem | null>(null);

  return (
    <section id="education" className="section">
      <div className="container">
        <SectionLabel id="education" />
        <h2 style={{ marginBottom: '40px' }}>Learning along the way</h2>

        <div className="journey-grid">

          {/* ── education ── */}
          <div>
            <div className="journey-col-label">
              cat education.log
            </div>

            <SectionState query={education} skeletons={2}>
              {(rows) =>
                rows.length ? (
                  <ol className="edu-timeline">
                    {[...rows]
                      .sort((a, b) => b.end_year - a.end_year)
                      .map((row) => (
                        <li key={row.id} className="edu-entry">
                          <span className="edu-year">{row.end_year}</span>
                          <div>
                            <div className="edu-degree">{row.degree}</div>
                            <div className="edu-institute">
                              {row.institute} · {row.location}
                            </div>
                            <span className="edu-score">{row.score_text}</span>
                          </div>
                        </li>
                      ))}
                  </ol>
                ) : <></>
              }
            </SectionState>
          </div>

          {/* ── certifications ── */}
          <div>
            <div className="journey-col-label">
              pip list --verified
            </div>

            <SectionState query={certifications} skeletons={2}>
              {(rows) =>
                rows.length ? (
                  <div className="cert-list">
                    {rows.map((item) => (
                      <article className="card cert-card" key={item.id}>
                        <span className="cert-check">✓</span>
                        <div className="cert-info">
                          <div className="cert-title">{item.title}</div>
                          {realText(item.issuer) && (
                            <div className="cert-issuer">{item.issuer}</div>
                          )}
                          {item.issue_date && (
                            <time className="cert-date" dateTime={item.issue_date}>
                              {item.issue_date}
                            </time>
                          )}
                        </div>
                        {(item.credential_url || item.image_path) && (
                          <div className="cert-links">
                            {item.image_path && (
                              <button
                                type="button"
                                className="cert-link"
                                onClick={() => setViewing({ src: item.image_path as string, title: item.title })}
                                aria-label={`View certificate: ${item.title}`}
                              >
                                <FileText size={12} /> certificate
                              </button>
                            )}
                            {item.credential_url && (
                              <a
                                className="cert-link"
                                href={item.credential_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                aria-label={`View credential: ${item.title}`}
                              >
                                <ExternalLink size={12} /> view
                              </a>
                            )}
                          </div>
                        )}
                      </article>
                    ))}
                  </div>
                ) : <></>
              }
            </SectionState>
          </div>
        </div>
      </div>
      <MediaModal item={viewing} onClose={() => setViewing(null)} />
    </section>
  );
}
