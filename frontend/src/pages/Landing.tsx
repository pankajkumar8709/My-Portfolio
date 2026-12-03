import { useProfile } from '../api/hooks';
import { usePageTitle } from '../hooks/usePageTitle';
import { IDENavbar } from '../components/layout/IDENavbar';
import { Footer } from '../components/layout/Footer';
import { Hero } from '../components/sections/Hero';
import { Dashboard } from '../components/sections/Dashboard';
import { About } from '../components/sections/About';
import { Experience } from '../components/sections/Experience';
import { Projects } from '../components/sections/Projects';
import { Skills } from '../components/sections/Skills';
import { Journey } from '../components/sections/Journey';
import { Contact } from '../components/sections/Contact';

export function Landing(): React.JSX.Element {
  const profile = useProfile();
  usePageTitle(
    profile.data?.meta_title ?? 'Pankaj Kumar Mahto | AI & Backend Engineer',
  );

  return (
    <>
      {/* very subtle scanline overlay */}
      <div className="scanline" aria-hidden="true" />

      {/* scroll progress bar */}
      <div className="scroll-progress" aria-hidden="true" />

      <a className="skip-link" href="#main">Skip to content</a>
      <IDENavbar />

      <main id="main" tabIndex={-1}>
        <Hero />
        <Dashboard />
        <About />
        <Experience />
        <Projects />
        <Skills />
        <Journey />
        <Contact />
      </main>

      <Footer />
    </>
  );
}
