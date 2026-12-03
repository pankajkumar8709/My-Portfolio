import { motion } from 'framer-motion';
import { Github, Linkedin, Mail, ArrowDown } from 'lucide-react';
import { useProfile, useProjects } from '../../api/hooks';
import { useReducedMotionSafe } from '../../hooks/useReducedMotionSafe';
import { HeroVisual } from '../three/HeroVisual';
import { TerminalWidget } from '../terminal/TerminalWidget';

export function Hero(): React.JSX.Element {
  const profileQuery = useProfile();
  const projectsQuery = useProjects();
  const profile = profileQuery.data;
  const projects = projectsQuery.data ?? [];
  const terminalReady = profileQuery.isSuccess && !projectsQuery.isPending;
  const reduced = useReducedMotionSafe();

  return (
    <section id="home" className="hero">
      {profile && <h1 className="sr-only">{profile.full_name}, {profile.headline}</h1>}
      <div className="container hero-grid">

        {/* ── left: terminal ── */}
        <motion.div
          className="terminal-wrap"
          initial={reduced ? false : { opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
        >
          {/* availability badge */}
          {profile?.open_to_work && (
            <div className="hero-badge" style={{ marginBottom: '20px' }}>
              <span className="pulse-dot" aria-hidden="true" />
              open_to_work = True
            </div>
          )}

          <TerminalWidget profile={profile} projects={projects} ready={terminalReady} />

          {/* action buttons */}
          <div style={{ display: 'flex', gap: '10px', marginTop: '20px', flexWrap: 'wrap' }}>
            <a href="#projects" className="btn btn-primary">
              View Projects
            </a>
            <a href="#contact" className="btn">
              Contact
            </a>
          </div>

          {/* social icon links */}
          <div className="hero-social">
            {profile?.github_url && (
              <a href={profile.github_url} target="_blank" rel="noopener noreferrer" aria-label="GitHub">
                <Github size={16} />
              </a>
            )}
            {profile?.linkedin_url && (
              <a href={profile.linkedin_url} target="_blank" rel="noopener noreferrer" aria-label="LinkedIn">
                <Linkedin size={16} />
              </a>
            )}
            {profile?.email && (
              <a href={`mailto:${profile.email}`} aria-label="Email">
                <Mail size={16} />
              </a>
            )}
          </div>
        </motion.div>

        {/* ── right: 3D network ── */}
        <div className="hero-art">
          <HeroVisual />
        </div>
      </div>

      <a className="scroll-cue" href="#highlights" aria-label="Scroll down">
        <ArrowDown size={18} />
      </a>
    </section>
  );
}
