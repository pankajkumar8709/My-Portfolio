import { Menu, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useProfile } from '../../api/hooks';

interface Tab {
  id:    string;
  label: string;
  ext:   string;
}

const TABS: Tab[] = [
  { id: 'home',       label: 'home',       ext: '.py'  },
  { id: 'highlights', label: 'dashboard',  ext: '.sh'  },
  { id: 'about',      label: 'about',      ext: '.md'  },
  { id: 'projects',   label: 'projects',   ext: '/'    },
  { id: 'skills',     label: 'skills',     ext: '.txt' },
  { id: 'education',  label: 'journey',    ext: '.log' },
  { id: 'contact',    label: 'contact',    ext: '.py'  },
];

export function IDENavbar(): React.JSX.Element {
  const { data: profile } = useProfile();
  const [active, setActive] = useState('home');
  const [open,   setOpen]   = useState(false);

  /* intersection-based active tab tracking */
  useEffect(() => {
    const nodes = TABS
      .map((t) => document.getElementById(t.id))
      .filter((n): n is HTMLElement => n !== null);

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) setActive(entry.target.id);
        });
      },
      { rootMargin: '-25% 0px -65% 0px' },
    );

    nodes.forEach((n) => observer.observe(n));
    return () => observer.disconnect();
  }, []);

  /* close mobile nav on resize to desktop */
  useEffect(() => {
    const mq = window.matchMedia('(min-width: 768px)');
    const h  = (): void => { if (mq.matches) setOpen(false); };
    mq.addEventListener('change', h);
    return () => mq.removeEventListener('change', h);
  }, []);

  const handleTabClick = (id: string): void => {
    setActive(id);
    setOpen(false);
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <header className="ide-navbar" role="banner">
      {/* ── top activity bar ── */}
      <div className="ide-topbar">
        <div className="ide-path">
          <span className="term-host">~</span>
          <span className="path-sep">/</span>
          <span>pankaj</span>
          <span className="path-sep">/</span>
          <span className="path-leaf">portfolio</span>
        </div>

        <div className="ide-topbar-actions">
          {profile?.resume_path && (
            <a
              className="ide-resume-btn"
              href={profile.resume_path}
              target="_blank"
              rel="noopener noreferrer"
            >
              resume.pdf ↗
            </a>
          )}

          <button
            className="ide-hamburger"
            aria-label={open ? 'Close navigation' : 'Open navigation'}
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>
      </div>

      {/* ── tab strip (desktop) ── */}
      <nav className="ide-tabs" aria-label="Main navigation">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            className={`ide-tab${active === tab.id ? ' active' : ''}`}
            onClick={() => handleTabClick(tab.id)}
            aria-current={active === tab.id ? 'page' : undefined}
          >
            <span className="tab-dot" aria-hidden="true" />
            {tab.label}
            <span className="tab-ext">{tab.ext}</span>
          </button>
        ))}
      </nav>

      {/* ── mobile slide-out nav ── */}
      <nav
        className={`ide-mobile-nav${open ? ' open' : ''}`}
        aria-label="Mobile navigation"
        aria-hidden={!open}
      >
        {TABS.map((tab) => (
          <a
            key={tab.id}
            href={`#${tab.id}`}
            className={active === tab.id ? 'active' : ''}
            onClick={() => handleTabClick(tab.id)}
          >
            {tab.label}
            <span className="mob-ext">{tab.ext}</span>
          </a>
        ))}

        {profile?.resume_path && (
          <a
            href={profile.resume_path}
            target="_blank"
            rel="noopener noreferrer"
            style={{ marginTop: '12px', color: 'var(--accent)', borderTop: '1px solid var(--border)', paddingTop: '16px' }}
          >
            resume.pdf ↗
          </a>
        )}
      </nav>
    </header>
  );
}
