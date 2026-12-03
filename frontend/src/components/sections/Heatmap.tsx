import { useMemo, useState } from 'react';
import type { ActivitySource, HeatmapDay } from '../../api/types';

// Fixed geometry so every panel and every year draws square cells at the same size.
const CELL = 11;
const GAP = 3;
const STEP = CELL + GAP;
const LEFT = 30;
const TOP = 18;
const COLUMNS = 54; // a calendar year spans at most 54 week columns
const WIDTH = LEFT + COLUMNS * STEP - GAP;
const HEIGHT = TOP + 7 * STEP - GAP;
const WEEKDAYS: Array<[number, string]> = [[1, 'Mon'], [3, 'Wed'], [5, 'Fri']];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

export const UNIT: Record<ActivitySource, [string, string]> = {
  github: ['contribution', 'contributions'],
  leetcode: ['submission', 'submissions'],
};

function parts(value: string): { year: number; month: number; day: number; weekday: number } {
  const [year, month, day] = value.split('-').map(Number);
  return { year, month: month - 1, day, weekday: new Date(Date.UTC(year, month - 1, day)).getUTCDay() };
}

export function describeDay(day: HeatmapDay, source: ActivitySource): string {
  const { year, month, day: date } = parts(day.date);
  const [one, many] = UNIT[source];
  const label = day.count === 0 ? `No ${many}` : `${day.count} ${day.count === 1 ? one : many}`;
  return `${label} on ${date} ${MONTHS[month]} ${year}`;
}

interface Cell { day: HeatmapDay; x: number; y: number }

function layout(items: HeatmapDay[]): { cells: Cell[]; months: Array<{ x: number; label: string }> } {
  if (!items.length) return { cells: [], months: [] };
  const offset = parts(items[0].date).weekday;
  const cells = items.map((day, index) => {
    const position = offset + index;
    return { day, x: LEFT + Math.floor(position / 7) * STEP, y: TOP + (position % 7) * STEP };
  });
  // A month's label sits over the first week column that starts inside that month.
  // The range's first month is labelled at column 0. If two labels would sit closer than
  // 3 columns, the leading partial month gives way to the next one.
  const months: Array<{ x: number; label: string; column: number }> = [];
  cells.forEach((cell, index) => {
    const { day, month } = parts(cell.day.date);
    if (index !== 0 && day !== 1) return;
    const position = offset + index;
    const column = index === 0 ? 0 : Math.ceil(position / 7);
    const previous = months[months.length - 1];
    if (previous && column - previous.column < 3) months.pop();
    months.push({ x: LEFT + column * STEP, label: MONTHS[month], column });
  });
  // A month that starts in the final, partial week has no column of its own to label.
  const lastColumn = Math.floor((offset + items.length - 1) / 7);
  return { cells, months: months.filter((month) => month.column <= lastColumn) };
}

export function Heatmap({ items, source, onHover }: {
  items: HeatmapDay[];
  source: ActivitySource;
  onHover: (day: HeatmapDay | null) => void;
}): React.JSX.Element {
  const { cells, months } = useMemo(() => layout(items), [items]);
  const [active, setActive] = useState<string | null>(null);
  const show = (day: HeatmapDay | null): void => { setActive(day?.date ?? null); onHover(day); };

  return (
    <div className="heatmap-scroll">
      <svg className="heatmap-svg" viewBox={`0 0 ${WIDTH} ${HEIGHT}`} role="group" aria-label={`Daily ${UNIT[source][1]}`}
        onMouseLeave={() => show(null)}>
        {months.map((month) => <text key={`${month.label}-${month.x}`} x={month.x} y={10}>{month.label}</text>)}
        {WEEKDAYS.map(([row, label]) => (
          <text key={label} x={LEFT - 6} y={TOP + row * STEP + CELL - 2} textAnchor="end">{label}</text>
        ))}
        {cells.map(({ day, x, y }) =>
          day.future ? (
            <rect key={day.date} className="heat-cell heat-future" x={x} y={y} width={CELL} height={CELL} rx={2} aria-hidden="true" />
          ) : (
            <rect
              key={day.date}
              className={`heat-cell heat-l${day.level}${active === day.date ? ' is-active' : ''}`}
              x={x} y={y} width={CELL} height={CELL} rx={2}
              tabIndex={0}
              aria-label={describeDay(day, source)}
              onMouseEnter={() => show(day)}
              onFocus={() => show(day)}
              onBlur={() => show(null)}
            >
              <title>{describeDay(day, source)}</title>
            </rect>
          ),
        )}
      </svg>
    </div>
  );
}

export function HeatLegend(): React.JSX.Element {
  return (
    <div className="heat-legend" aria-hidden="true">
      <span>Less</span>
      <svg width={5 * STEP - GAP} height={CELL} viewBox={`0 0 ${5 * STEP - GAP} ${CELL}`}>
        {[0, 1, 2, 3, 4].map((level) => (
          <rect key={level} className={`heat-cell heat-l${level}`} x={level * STEP} y={0} width={CELL} height={CELL} rx={2} />
        ))}
      </svg>
      <span>More</span>
    </div>
  );
}