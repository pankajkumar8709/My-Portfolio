import { useInView } from 'framer-motion';
import { useRef } from 'react';
import { useSkills } from '../../api/hooks';
import { SkillIcon } from '../../lib/iconMap';
import { SectionState } from '../ui/SectionState';
import { SectionLabel } from '../../lib/sections';

function SkillBar({ level }: { level: number | null }): React.JSX.Element {
  const ref    = useRef<HTMLDivElement>(null);
  const inView = useInView(ref, { once: true, amount: 0.5 });
  const pct    = level != null ? (level / 5) * 100 : 0;

  return (
    <div className="skill-bar-track" ref={ref}>
      <div
        className="skill-bar-fill"
        style={{
          transform: inView ? `scaleX(${pct / 100})` : 'scaleX(0)',
          transition: inView
            ? 'transform 0.9s cubic-bezier(0.22, 1, 0.36, 1)'
            : 'none',
        }}
      />
    </div>
  );
}

export function Skills(): React.JSX.Element {
  const query = useSkills();

  return (
    <section id="skills" className="section">
      <div className="container">
        <SectionLabel id="skills" />
        <h2 style={{ marginBottom: '14px' }}>Tools I work with</h2>
        <p style={{ marginBottom: '36px', fontFamily: 'JetBrains Mono Variable, monospace', fontSize: '0.8rem' }}>
          $ ls -la skills/
        </p>

        <SectionState query={query} skeletons={4}>
          {(categories) =>
            categories.length ? (
              <div className="skills-container">
                {categories.map((cat) => {
                  const visible = cat.skills.filter((s) => s.is_visible);
                  if (!visible.length) return null;

                  return (
                    <div className="skill-category-block" key={cat.id}>
                      <div className="skill-cat-header">
                        <span className="skill-cat-prompt">drwxr-xr-x</span>
                        <span className="skill-cat-name">{cat.name}</span>
                        <span className="skill-cat-slash">/</span>
                      </div>

                      <div className="skill-list">
                        {visible.map((skill) => (
                          <div className="skill-row" key={skill.id}>
                            <div className="skill-icon">
                              <SkillIcon iconKey={skill.icon_key} label={skill.name} />
                            </div>
                            <span className="skill-name">{skill.name}</span>
                            {skill.level != null && (
                              <>
                                <SkillBar level={skill.level} />
                                <span className="skill-level-text">{skill.level}/5</span>
                              </>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : <></>
          }
        </SectionState>
      </div>
    </section>
  );
}
