import type { UseQueryResult } from '@tanstack/react-query';

export function SectionState<T>({
  query,
  children,
  skeletons = 2,
}: {
  query:     UseQueryResult<T>;
  children:  (data: T) => React.ReactNode;
  skeletons?: number;
}): React.JSX.Element {
  if (query.isLoading) {
    return (
      <div
        className="grid-skeletons"
        aria-label="Loading section"
        style={{ gridTemplateColumns: `repeat(${Math.min(skeletons, 3)}, 1fr)` }}
      >
        {Array.from({ length: skeletons }, (_, i) => (
          <div className="skeleton" key={i} />
        ))}
      </div>
    );
  }

  if (query.isError) {
    return (
      <div className="error-state">
        <span style={{ fontFamily: 'JetBrains Mono Variable, monospace', fontSize: '0.8rem', color: 'var(--red)' }}>
          // error: could not load this section
        </span>
        <button
          className="btn"
          style={{ marginLeft: 'auto' }}
          onClick={() => void query.refetch()}
        >
          retry
        </button>
      </div>
    );
  }

  if (query.data === undefined) return <></>;
  return <>{children(query.data)}</>;
}
