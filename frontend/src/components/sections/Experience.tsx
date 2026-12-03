import { ExternalLink } from 'lucide-react';
import { useExperience } from '../../api/hooks';
import type { Experience as ExperienceItem } from '../../api/types';
import { employmentLabel, experiencePeriod } from '../../lib/experience';
import { SectionLabel } from '../../lib/sections';

function Entry({ item }: { item: ExperienceItem }): React.JSX.Element {
  const company = item.company_url
    ? <a href={item.company_url} target="_blank" rel="noopener noreferrer">{item.company} <ExternalLink size={11} aria-hidden="true" /></a>
    : item.company;

  return (
    <li className={`exp-entry${item.is_current ? ' is-current' : ''}`}>
      <span className="exp-dot" aria-hidden="true" />
      <article className="exp-card">
        <header className="exp-head">
          {item.logo_path && <img className="exp-logo" src={item.logo_path} alt="" loading="lazy" />}
          <div className="exp-title">
            <h3>{item.role}</h3>
            <div className="exp-company">{company}</div>
          </div>
          <span className="exp-type">{employmentLabel(item.employment_type)}</span>
        </header>
        <div className="exp-meta">
          <time dateTime={item.start_date}>{experiencePeriod(item.start_date, item.end_date, item.is_current)}</time>
          {item.location && <span>{item.location}</span>}
          {item.is_current && <span className="exp-now">current</span>}
        </div>
        {item.summary && <p className="exp-summary">{item.summary}</p>}
        {item.highlights.length > 0 && (
          <ul className="exp-highlights">
            {item.highlights.map((line) => <li key={line}>{line}</li>)}
          </ul>
        )}
        {item.tech_stack.length > 0 && (
          <div className="exp-stack">{item.tech_stack.map((tag) => <span className="chip" key={tag}>{tag}</span>)}</div>
        )}
      </article>
    </li>
  );
}

/** Renders nothing until the section is switched on in the admin and has at least one visible entry. */
export function Experience(): React.JSX.Element | null {
  const { data } = useExperience();
  if (!data?.length) return null;

  return (
    <section id="experience" className="section">
      <div className="container">
        <SectionLabel id="experience" />
        <h2 style={{ marginBottom: '40px' }}>Where I have worked</h2>
        <ol className="exp-timeline">
          {data.map((item) => <Entry item={item} key={item.id} />)}
        </ol>
      </div>
    </section>
  );
}