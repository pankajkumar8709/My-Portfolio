import { useHeatmap } from '../../api/hooks';
import { SectionState } from '../ui/SectionState';

// amber color scale — 5 levels
const COLORS = [
  'rgba(255,255,255,0.05)',
  '#451a03',
  '#78350f',
  '#b45309',
  '#f59e0b',
];

export function Heatmap(): React.JSX.Element {
  const query = useHeatmap();

  return (
    <SectionState query={query} skeletons={1}>
      {(data) => {
        const dates  = data.items;
        const offset = dates.length
          ? new Date(`${dates[0].date}T00:00:00`).getDay()
          : 0;
        const cells   = [...Array.from({ length: offset }, () => null), ...dates];
        const columns = Array.from({ length: 53 }, (_, col) =>
          cells.slice(col * 7, col * 7 + 7),
        );

        return (
          <div className="heatmap-panel">
            <div className="heatmap-header">
              <div>
                <h3>activity — last 365 days</h3>
                <p>{data.total_active_days} active days</p>
              </div>
              <div className="heat-legend">
                <span>less</span>
                {COLORS.map((bg, i) => (
                  <i key={i} style={{ background: bg }} />
                ))}
                <span>more</span>
              </div>
            </div>

            {data.total_active_days === 0 && (
              <p style={{ fontFamily: 'JetBrains Mono Variable', fontSize: '0.8rem' }}>
                // no activity logged yet
              </p>
            )}

            <div
              className="heatmap-scroll"
              role="group"
              aria-label="Activity heatmap for the last 365 days"
            >
              <svg
                className="heatmap-svg"
                viewBox="0 0 795 88"
                role="img"
                aria-label="Daily contribution activity"
              >
                <g className="month-labels">
                  {columns.map((col, idx) => {
                    const first = col.find((d) => d !== null);
                    if (!first) return null;
                    const date = new Date(`${first.date}T00:00:00`);
                    return date.getDate() <= 7 ? (
                      <text key={idx} x={idx * 15} y="10">
                        {date.toLocaleString('en', { month: 'short' })}
                      </text>
                    ) : null;
                  })}
                </g>

                {columns.map((col, x) =>
                  col.map((day, y) =>
                    day ? (
                      <rect
                        key={day.date}
                        x={x * 15}
                        y={18 + y * 10}
                        width="12"
                        height="7"
                        rx="2"
                        fill={COLORS[day.level]}
                        tabIndex={0}
                        aria-label={`${day.count} contributions on ${new Date(`${day.date}T00:00:00`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}`}
                      >
                        <title>
                          {day.count} contributions on{' '}
                          {new Date(`${day.date}T00:00:00`).toLocaleDateString('en-GB', {
                            day: 'numeric', month: 'short', year: 'numeric',
                          })}
                        </title>
                      </rect>
                    ) : null,
                  ),
                )}
              </svg>
            </div>
          </div>
        );
      }}
    </SectionState>
  );
}
