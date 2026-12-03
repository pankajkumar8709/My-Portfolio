import type { EmploymentType } from '../api/types';

export const EMPLOYMENT_TYPES: Array<[EmploymentType, string]> = [
  ['internship', 'Internship'],
  ['full_time', 'Full-time'],
  ['part_time', 'Part-time'],
  ['contract', 'Contract'],
  ['freelance', 'Freelance'],
  ['research', 'Research'],
  ['volunteer', 'Volunteer'],
  ['other', 'Other'],
];

export function employmentLabel(type: string): string {
  return EMPLOYMENT_TYPES.find(([value]) => value === type)?.[1] ?? type;
}

function monthYear(value: string): string {
  const [year, month] = value.split('-').map(Number);
  return new Date(Date.UTC(year, month - 1, 1)).toLocaleString('en', { month: 'short', year: 'numeric', timeZone: 'UTC' });
}

/** Whole months between two ISO dates, counting both the first and the last month. */
function monthsBetween(start: string, end: string): number {
  const [sy, sm] = start.split('-').map(Number);
  const [ey, em] = end.split('-').map(Number);
  return Math.max(1, (ey - sy) * 12 + (em - sm) + 1);
}

function durationText(months: number): string {
  const years = Math.floor(months / 12);
  const rest = months % 12;
  const parts = [years && `${years} yr${years > 1 ? 's' : ''}`, rest && `${rest} mo${rest > 1 ? 's' : ''}`].filter(Boolean);
  return parts.join(' ');
}

/** "May 2026 – Jul 2026 · 3 mos" or "May 2026 – Present · 2 mos". */
export function experiencePeriod(start: string, end: string | null, current: boolean, today = new Date()): string {
  const endIso = current || !end ? today.toISOString().slice(0, 10) : end;
  return `${monthYear(start)} – ${current || !end ? 'Present' : monthYear(end)} · ${durationText(monthsBetween(start, endIso))}`;
}