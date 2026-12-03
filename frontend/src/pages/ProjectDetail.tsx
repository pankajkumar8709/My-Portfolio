import { AnimatePresence, motion } from 'framer-motion';
import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { isPlaceholder, realText } from '../lib/placeholder';
import { isPdf } from '../lib/media';
import { FileText } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import { useProject, useProjects } from '../api/hooks';
import { usePageTitle } from '../hooks/usePageTitle';
import { SectionState } from '../components/ui/SectionState';

export function ProjectDetail(): React.JSX.Element {
  const { slug = '' }   = useParams();
  const project         = useProject(slug);
  const projects        = useProjects();
  const [image, setImage] = useState<string | null>(null);

  usePageTitle(
    project.data
      ? `${project.data.title} | Pankaj Kumar Mahto`
      : 'Project | Pankaj Kumar Mahto',
  );

  useEffect(() => {
    const close = (e: KeyboardEvent): void => { if (e.key === 'Escape') setImage(null); };
    window.addEventListener('keydown', close);
    return () => window.removeEventListener('keydown', close);
  }, []);

  return (
    <>
      <main className="detail-wrap">
        <div className="container detail-container">

          {/* breadcrumb */}
          <div className="detail-breadcrumb">
            <Link to="/#projects">~/projects</Link>
            <span className="sep">/</span>
            <span>{slug}</span>
            <span className="sep">/</span>
            <span>README.md</span>
          </div>

          <SectionState query={project} skeletons={3}>
            {(item) => {
              const list     = projects.data ?? [];
              const idx      = list.findIndex((e) => e.slug === item.slug);
              const previous = idx > 0        ? list[idx - 1] : undefined;
              const next     = idx >= 0       ? list[idx + 1] : undefined;
              const video    = item.demo_video_url;
              const youtube  = video?.match(/(?:youtube\.com\/watch\?v=|youtu\.be\/)([\w-]+)/);

              return (
                <article>
                  <header className="detail-header">
                    {/* status */}
                    <div className="detail-status-row">
                      <span
                        className={`status-dot ${item.status === 'completed' ? 'live' : 'pending'}`}
                        style={{ width: 8, height: 8 }}
                      />
                      <span
                        style={{
                          fontFamily: 'JetBrains Mono Variable, monospace',
                          fontSize: '0.75rem',
                          color: item.status === 'completed' ? 'var(--green)' : 'var(--accent)',
                        }}
                      >
                        {item.status === 'completed' ? 'completed' : 'in_progress'}
                      </span>
                    </div>

                    <h1>{item.title}</h1>
                    <p>{item.tagline}</p>

                    <div className="detail-stack">
                      {item.tech_stack.map((tag) => (
                        <span className="chip" key={tag}>{tag}</span>
                      ))}
                    </div>

                    <div className="detail-actions">
                      {item.github_url && (
                        <a className="btn" href={item.github_url} target="_blank" rel="noopener noreferrer">
                          github ↗
                        </a>
                      )}
                      {item.live_url && (
                        <a className="btn btn-primary" href={item.live_url} target="_blank" rel="noopener noreferrer">
                          live demo ↗
                        </a>
                      )}
                      {video && (
                        <a className="btn" href={video} target="_blank" rel="noopener noreferrer">
                          watch demo ↗
                        </a>
                      )}
                    </div>
                  </header>

                  {item.cover_image && (
                    <img className="detail-cover" src={item.cover_image} alt={`${item.title} cover`} />
                  )}

                  {/* content sections */}
                  {([
                    ['The problem',                  item.problem],
                    ['The solution',                 item.solution],
                    ['How it works',                 item.how_it_works_md],
                    ['Challenges & what I learned',  item.challenges],
                    ['Results',                      item.results],
                  ] as [string, string | null][]).map(([heading, content]) =>
                    realText(content) ? (
                      <section className="detail-section" key={heading}>
                        <h2>{heading}</h2>
                        {heading === 'How it works'
                          ? <ReactMarkdown>{content}</ReactMarkdown>
                          : <p>{content}</p>
                        }
                      </section>
                    ) : null,
                  )}

                  {item.features.filter((f) => !isPlaceholder(f)).length > 0 && (
                    <section className="detail-section">
                      <h2>Key features</h2>
                      <ul>
                        {item.features.filter((f) => !isPlaceholder(f)).map((f) => <li key={f}>{f}</li>)}
                      </ul>
                    </section>
                  )}

                  {item.screenshots.length > 0 && (
                    <section className="detail-section">
                      <h2>Screenshots</h2>
                      <div className="screenshot-grid">
                        {item.screenshots.map((src) => (
                          isPdf(src) ? (
                            <a
                              key={src}
                              className="screenshot-file"
                              href={src}
                              target="_blank"
                              rel="noopener noreferrer"
                              aria-label="Open PDF in a new tab"
                            >
                              <FileText size={28} />
                              <span>PDF</span>
                            </a>
                          ) : (
                            <button
                              key={src}
                              onClick={() => setImage(src)}
                              aria-label="Open screenshot"
                            >
                              <img src={src} alt={`${item.title} screenshot`} />
                            </button>
                          )
                        ))}
                      </div>
                    </section>
                  )}

                  {video && (
                    <section className="detail-section">
                      <h2>Demo video</h2>
                      {youtube
                        ? (
                          <iframe
                            title={`${item.title} demo`}
                            src={`https://www.youtube-nocookie.com/embed/${youtube[1]}`}
                            allowFullScreen
                          />
                        )
                        : <a href={video} target="_blank" rel="noopener noreferrer">Open demo video ↗</a>
                      }
                    </section>
                  )}

                  {/* pagination */}
                  <nav className="detail-pagination" aria-label="Adjacent projects">
                    {previous && (
                      <Link to={`/projects/${previous.slug}`}>
                        ← {previous.title}
                      </Link>
                    )}
                    {next && (
                      <Link to={`/projects/${next.slug}`} style={{ marginLeft: 'auto' }}>
                        {next.title} →
                      </Link>
                    )}
                  </nav>
                </article>
              );
            }}
          </SectionState>
        </div>
      </main>

      {/* lightbox */}
      <AnimatePresence>
        {image && (
          <motion.div
            className="lightbox"
            role="dialog"
            aria-modal="true"
            aria-label="Screenshot viewer"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setImage(null)}
          >
            <motion.img
              src={image}
              alt="Project screenshot enlarged"
              onClick={(e) => e.stopPropagation()}
            />
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
