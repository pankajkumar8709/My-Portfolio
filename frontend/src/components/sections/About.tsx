import ReactMarkdown from 'react-markdown';
import { useEducation, useProfile, useProjects } from '../../api/hooks';
import type { Project } from '../../api/types';
import { SectionState } from '../ui/SectionState';
import { SectionLabel } from '../../lib/sections';

/** The four technologies used most across featured projects (or all projects if none are featured). */
function topStack(projects: Project[]): string[] {
  const pool = projects.some((p) => p.is_featured) ? projects.filter((p) => p.is_featured) : projects;
  const counts = new Map<string, number>();
  pool.forEach((p) => p.tech_stack.forEach((tag) => counts.set(tag, (counts.get(tag) ?? 0) + 1)));
  return [...counts.entries()].sort((a, b) => b[1] - a[1]).slice(0, 4).map(([tag]) => tag);
}

export function About(): React.JSX.Element {
  const profile   = useProfile();
  const education = useEducation();
  const projects  = useProjects();
  const focus     = topStack(projects.data ?? []);

  return (
    <section id="about" className="section">
      <div className="container">
        <SectionLabel id="about" />
        <h2 style={{ marginBottom: '40px' }}>Who I am</h2>

        <SectionState query={profile} skeletons={1}>
          {(person) => (
            <div className="about-grid">

              {/* ── left: photo ── */}
              <div className="about-photo-wrap">
                <div className="about-photo-frame">
                  {person.photo_path
                    ? <img src={person.photo_path} alt={person.full_name} />
                    : (
                      <div className="about-initials">
                        {person.full_name.split(/\s+/).map((w) => w[0]).slice(0, 2).join('')}
                      </div>
                    )
                  }
                </div>

                {person.open_to_work && (
                  <div className="about-status-badge">
                    <span
                      style={{
                        width: 7, height: 7, borderRadius: '50%',
                        background: 'var(--green)',
                        boxShadow: '0 0 8px var(--green)',
                        display: 'inline-block',
                      }}
                    />
                    open to work
                  </div>
                )}
              </div>

              {/* ── right: code block + bio ── */}
              <div className="about-content">

                {/* syntax-highlighted profile object */}
                <SectionState query={education} skeletons={0}>
                  {(rows) => {
                    const degree = rows.find((r) => r.degree.toLowerCase().includes('bachelor'));
                    const cgpa   = degree?.score_text.split(' CGPA')[0] ?? null;
                    const year   = degree?.end_year ?? null;

                    return (
                      <div className="code-block">
                        <div className="code-block-header">
                          <span className="cb-dot red" />
                          <span className="cb-dot yellow" />
                          <span className="cb-dot green" />
                          <span className="code-block-filename">about.py</span>
                        </div>
                        <div className="code-block-body">
                          <span className="cb-line cb-comment"># profile object</span>
                          <span className="cb-line">&nbsp;</span>
                          <span className="cb-line">
                            <span className="cb-var">profile</span>
                            <span className="cb-eq"> = </span>
                            <span className="cb-fn">Engineer</span>
                            <span className="cb-punct">(</span>
                          </span>
                          <span className="cb-line">
                            <span className="cb-indent" />
                            <span className="cb-key">name</span>
                            <span className="cb-eq">    = </span>
                            <span className="cb-str">"{person.full_name}"</span>
                            <span className="cb-punct">,</span>
                          </span>
                          <span className="cb-line">
                            <span className="cb-indent" />
                            <span className="cb-key">role</span>
                            <span className="cb-eq">    = </span>
                            <span className="cb-str">"{person.headline}"</span>
                            <span className="cb-punct">,</span>
                          </span>
                          <span className="cb-line">
                            <span className="cb-indent" />
                            <span className="cb-key">location</span>
                            <span className="cb-eq"> = </span>
                            <span className="cb-str">"{person.location}"</span>
                            <span className="cb-punct">,</span>
                          </span>
                          {focus.length > 0 && (<span className="cb-line">
                            <span className="cb-indent" />
                            <span className="cb-key">focus</span>
                            <span className="cb-eq">   = </span>
                            <span className="cb-punct">[</span>
                            {focus.map((item, index) => (
                              <span key={item}>
                                <span className="cb-punct">"</span>
                                <span className="cb-str">{item}</span>
                                <span className="cb-punct">{index < focus.length - 1 ? '", ' : '"'}</span>
                              </span>
                            ))}
                            <span className="cb-punct">],</span>
                          </span>)}
                          <span className="cb-line">
                            <span className="cb-indent" />
                            <span className="cb-key">open_to_work</span>
                            <span className="cb-eq"> = </span>
                            <span className="cb-bool">{person.open_to_work ? 'True' : 'False'}</span>
                            <span className="cb-punct">,</span>
                          </span>
                          {cgpa && (
                            <span className="cb-line">
                              <span className="cb-indent" />
                              <span className="cb-key">cgpa</span>
                              <span className="cb-eq">    = </span>
                              <span className="cb-num">{cgpa}</span>
                              <span className="cb-punct">,</span>
                            </span>
                          )}
                          {year && (
                            <span className="cb-line">
                              <span className="cb-indent" />
                              <span className="cb-key">class_of</span>
                              <span className="cb-eq"> = </span>
                              <span className="cb-num">{year}</span>
                              <span className="cb-punct">,</span>
                            </span>
                          )}
                          <span className="cb-line"><span className="cb-punct">)</span></span>
                        </div>
                      </div>
                    );
                  }}
                </SectionState>

                {/* bio prose */}
                <div className="about-bio">
                  <ReactMarkdown>{person.about_md}</ReactMarkdown>
                </div>

                {/* mini facts */}
                <SectionState query={education} skeletons={0}>
                  {(rows) => {
                    const degree = rows.find((r) => r.degree.toLowerCase().includes('bachelor'));
                    return (
                      <div className="mini-facts">
                        <div className="mini-fact">
                          <span className="mini-fact-label">location</span>
                          <span className="mini-fact-value">{person.location}</span>
                        </div>
                        {degree && (
                          <>
                            <div className="mini-fact">
                              <span className="mini-fact-label">class of</span>
                              <span className="mini-fact-value">{degree.end_year}</span>
                            </div>
                            <div className="mini-fact">
                              <span className="mini-fact-label">cgpa</span>
                              <span className="mini-fact-value">{degree.score_text.split(' CGPA')[0]}</span>
                            </div>
                          </>
                        )}
                      </div>
                    );
                  }}
                </SectionState>
              </div>
            </div>
          )}
        </SectionState>
      </div>
    </section>
  );
}
