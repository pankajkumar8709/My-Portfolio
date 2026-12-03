import { useExperience } from '../api/hooks';

/** Page sections in order. Optional ones are left out of the numbering and the navbar while hidden. */
export const SECTIONS = [
  { id: 'home', label: 'home', ext: '.py' },
  { id: 'highlights', label: 'dashboard', ext: '.sh' },
  { id: 'about', label: 'about', ext: '.md' },
  { id: 'experience', label: 'experience', ext: '.json', optional: true },
  { id: 'projects', label: 'projects', ext: '/' },
  { id: 'skills', label: 'skills', ext: '.txt' },
  { id: 'education', label: 'journey', ext: '.log' },
  { id: 'contact', label: 'contact', ext: '.py' },
] as const;

export type SectionId = (typeof SECTIONS)[number]['id'];

/** True when the Experience section has entries to show (the API returns none while it is switched off). */
export function useShowExperience(): boolean {
  return (useExperience().data?.length ?? 0) > 0;
}

export function useVisibleSections(): Array<(typeof SECTIONS)[number]> {
  const showExperience = useShowExperience();
  return SECTIONS.filter((section) => section.id !== 'experience' || showExperience);
}

/** "// 03  experience" style label, numbered by position among the sections currently shown. */
export function SectionLabel({ id }: { id: Exclude<SectionId, 'home'> }): React.JSX.Element {
  const visible = useVisibleSections().filter((section) => section.id !== 'home');
  const index = visible.findIndex((section) => section.id === id);
  const label = SECTIONS.find((section) => section.id === id)?.label ?? id;
  return <div className="section-label">// {String(index + 1).padStart(2, '0')} &nbsp;{label}</div>;
}