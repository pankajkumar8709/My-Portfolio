import { useState } from 'react';
import { useActivity } from '../../api/hooks';
import type { ActivitySource, ActivitySummary, HeatmapDay } from '../../api/types';
import { SectionState } from '../ui/SectionState';
import { describeDay, HeatLegend, Heatmap, UNIT } from './Heatmap';

const TITLES: Record<ActivitySource, string> = { github: 'GitHub contributions', leetcode: 'LeetCode submissions' };
const SITE: Record<ActivitySource, string> = { github: 'GitHub', leetcode: 'LeetCode' };

function profileUrl(data: ActivitySummary): string {
  return data.source === 'github' ? `https://github.com/${data.username}` : `https://leetcode.com/u/${data.username}/`;
}

function num(value: unknown): number | string {
  return typeof value === 'number' ? value : '–';
}

function chips(data: ActivitySummary): Array<[string, number | string]> {
  const s = data.stats;
  const streaks: Array<[string, number | string]> = [
    ['active days', data.total_active_days],
    ['best streak', `${data.longest_streak} d`],
    ...(data.year === null ? [['current streak', `${data.current_streak} d`] as [string, string]] : []),
  ];
  if (data.source === 'github') {
    return [['contributions', data.total_count], ['commits', num(s.commits)], ['pull requests', num(s.pull_requests)], ...streaks];
  }
  return [
    ['submissions', data.total_count],
    ...streaks,
    ['solved · all time', num(s.solved)],
    ['easy / med / hard', `${num(s.easy)} / ${num(s.medium)} / ${num(s.hard)}`],
  ];
}

function sinceText(data: ActivitySummary): string {
  const since = data.stats.since;
  if (data.source === 'github' && typeof since === 'string') {
    const [year, month] = since.split('-').map(Number);
    return `on GitHub since ${new Date(Date.UTC(year, month - 1, 1)).toLocaleString('en', { month: 'short', year: 'numeric', timeZone: 'UTC' })}`;
  }
  const first = data.years[data.years.length - 1];
  return first ? `active since ${first}` : '';
}

function Panel({ source, data, year, setYear, loading }: {
  source: ActivitySource;
  data: ActivitySummary;
  year: number | null;
  setYear: (year: number | null) => void;
  loading: boolean;
}): React.JSX.Element {
  const [hovered, setHovered] = useState<HeatmapDay | null>(null);
  const period = year === null ? 'in the last 12 months' : `in ${year}`;
  const unit = UNIT[source][data.total_count === 1 ? 0 : 1];

  return (
    <div className={`heatmap-panel activity-panel activity-${source}${loading ? ' is-loading' : ''}`}>
      <div className="activity-head">
        <div>
          <h3>{TITLES[source]}</h3>
          <p>
            <a href={profileUrl(data)} target="_blank" rel="noopener noreferrer">@{data.username}</a>
            {sinceText(data) && <> · {sinceText(data)}</>}
          </p>
        </div>
        <div className="year-pills" role="group" aria-label={`${SITE[source]} period`}>
          <button type="button" className="year-pill" aria-pressed={year === null} onClick={() => setYear(null)}>Last 12 months</button>
          {data.years.map((item) => (
            <button type="button" className="year-pill" key={item} aria-pressed={year === item} onClick={() => setYear(item)}>{item}</button>
          ))}
        </div>
      </div>

      <div className="activity-chips">
        {chips(data).map(([label, value]) => (
          <div className="activity-chip" key={label}><strong>{value}</strong><span>{label}</span></div>
        ))}
      </div>

      <Heatmap items={data.items} source={source} onHover={setHovered} />

      <div className="activity-foot">
        <span aria-live="polite">
          {hovered ? describeDay(hovered, source) : `${data.total_count} ${unit} ${period}`}
        </span>
        <HeatLegend />
      </div>
      {source === 'leetcode' && <p className="activity-note">LeetCode counts every submission, accepted or not.</p>}
    </div>
  );
}

export function ActivityPanel({ source }: { source: ActivitySource }): React.JSX.Element {
  const [year, setYear] = useState<number | null>(null);
  const query = useActivity(source, year);
  return (
    <SectionState query={query} skeletons={1}>
      {(data) => data.synced
        ? <Panel source={source} data={data} year={year} setYear={setYear} loading={query.isPlaceholderData} />
        : <></>}
    </SectionState>
  );
}