import { useMemo, useState } from 'react';
import { Github, ExternalLink, FileText } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useProjects } from '../../api/hooks';
import { SectionState } from '../ui/SectionState';
import { TiltCard } from '../ui/TiltCard';
import type { Project } from '../../api/types';
import { SectionLabel } from '../../lib/sections';

const MINOR_WORDS = new Set(['a', 'an', 'and', 'by', 'for', 'from', 'in', 'of', 'on', 'the', 'to', 'using', 'with']);

/** "Legal Assistant using RAG" -> "LAR"; skips small words and ignores punctuation and numbers. */
function coverInitials(title: string): string {
  const words = title.replace(/[^\p{L}\s-]/gu, ' ').split(/[\s-]+/).filter((w) => w && !MINOR_WORDS.has(w.toLowerCase()));
  return words.slice(0, 3).map((w) => w[0].toUpperCase()).join('') || title.slice(0, 2).toUpperCase();
}

function StatusLabel({ status }: { status: Project['status'] }): React.JSX.Element {
  return status === 'completed'
    ? <span className="project-status-row"><span className="status-dot live" style={{ width: 7, height: 7 }} />&nbsp;<span className="ps-label">completed</span></span>
    : <span className="project-status-row"><span className="status-dot pending" style={{ width: 7, height: 7 }} />&nbsp;<span className="ps-label wip">in_progress</span></span>;
}

function FeaturedCard({ project, flip }: { project: Project; flip: boolean }): React.JSX.Element {
  const initials = coverInitials(project.title);

  return (
    <TiltCard className={`project-card-featured${flip ? ' flip' : ''}`}>
      {/* cover */}
      <div className="project-cover">
        {project.cover_image
          ? <img src={project.cover_image} alt={`${project.title} cover`} />
          : <div className="project-cover-fallback" aria-hidden="true">{initials}</div>
        }
      </div>

      {/* info */}
      <div className="project-info">
        <StatusLabel status={project.status} />

        <h3>{project.title}</h3>
        <p className="project-tagline">{project.tagline}</p>

        <div className="project-stack">
          {project.tech_stack.slice(0, 5).map((tag) => (
            <span className="chip" key={tag}>{tag}</span>
          ))}
          {project.tech_stack.length > 5 && (
            <span className="chip">+{project.tech_stack.length - 5}</span>
          )}
        </div>

        <div className="project-actions">
          {project.github_url && (
            <a className="btn" href={project.github_url} target="_blank" rel="noopener noreferrer">
              <Github size={14} /> github
            </a>
          )}
          {project.live_url && (
            <a className="btn" href={project.live_url} target="_blank" rel="noopener noreferrer">
              <ExternalLink size={14} /> live
            </a>
          )}
          <Link className="btn btn-primary" to={`/projects/${project.slug}`}>
            <FileText size={14} /> case study
          </Link>
        </div>
      </div>
    </TiltCard>
  );
}

function GridCard({ project }: { project: Project }): React.JSX.Element {
  const initials = coverInitials(project.title);

  return (
    <TiltCard className="project-card-grid">
      <div className="project-cover">
        {project.cover_image
          ? <img src={project.cover_image} alt={`${project.title} cover`} />
          : <div className="project-cover-fallback" aria-hidden="true">{initials}</div>
        }
      </div>

      <div className="project-info">
        <StatusLabel status={project.status} />
        <h3 style={{ marginTop: '6px' }}>{project.title}</h3>
        <p className="project-tagline">{project.tagline}</p>

        <div className="project-stack" style={{ marginTop: '10px' }}>
          {project.tech_stack.slice(0, 4).map((tag) => (
            <span className="chip" key={tag}>{tag}</span>
          ))}
          {project.tech_stack.length > 4 && (
            <span className="chip">+{project.tech_stack.length - 4}</span>
          )}
        </div>

        <div className="project-actions">
          {project.github_url && (
            <a className="btn btn-ghost" href={project.github_url} target="_blank" rel="noopener noreferrer">
              <Github size={13} />
            </a>
          )}
          {project.live_url && (
            <a className="btn btn-ghost" href={project.live_url} target="_blank" rel="noopener noreferrer">
              <ExternalLink size={13} />
            </a>
          )}
          <Link className="btn" to={`/projects/${project.slug}`} style={{ marginLeft: 'auto' }}>
            case study →
          </Link>
        </div>
      </div>
    </TiltCard>
  );
}

export function Projects(): React.JSX.Element {
  const query = useProjects();
  const [filter, setFilter] = useState('All');

  const tags = useMemo(() => {
    const counts = new Map<string, number>();
    for (const p of query.data ?? []) {
      for (const tag of p.tech_stack) counts.set(tag, (counts.get(tag) ?? 0) + 1);
    }
    return [...counts].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([t]) => t);
  }, [query.data]);

  return (
    <section id="projects" className="section">
      <div className="container">
        <SectionLabel id="projects" />
        <h2 style={{ marginBottom: '8px' }}>Things I have built</h2>
        <div className="projects-header-line" style={{ marginBottom: '32px' }}>
          git log --oneline projects/
        </div>

        <SectionState query={query} skeletons={3}>
          {(projects) => {
            if (!projects.length) return <></>;
            const featured = projects.filter((p) => p.is_featured);
            const rest     = projects.filter(
              (p) => !p.is_featured && (filter === 'All' || p.tech_stack.includes(filter)),
            );

            return (
              <>
                {/* featured large cards */}
                {featured.length > 0 && (
                  <div className="featured-projects">
                    {featured.map((p, i) => (
                      <FeaturedCard key={p.id} project={p} flip={i % 2 !== 0} />
                    ))}
                  </div>
                )}

                {/* filter bar */}
                {rest.length > 0 && (
                  <div
                    className="filter-bar"
                    role="group"
                    aria-label="Filter projects by technology"
                  >
                    {['All', ...tags].map((tag) => (
                      <button
                        key={tag}
                        className={`filter-chip${filter === tag ? ' active' : ''}`}
                        onClick={() => setFilter(tag)}
                        aria-pressed={filter === tag}
                      >
                        {tag}
                      </button>
                    ))}
                  </div>
                )}

                {/* grid */}
                {rest.length > 0 && (
                  <div className="project-grid">
                    {rest.map((p) => <GridCard key={p.id} project={p} />)}
                  </div>
                )}
              </>
            );
          }}
        </SectionState>
      </div>
    </section>
  );
}
