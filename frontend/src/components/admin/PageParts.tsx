import type { ReactNode } from 'react';

export function PageHeading({ label, title, children }: { label: string; title: string; children?: ReactNode }): React.JSX.Element {
  return (
    <div className="admin-page-heading">
      <div>
        <div className="section-label">{label}</div>
        <h1>{title}</h1>
      </div>
      {children && <div className="admin-page-actions">{children}</div>}
    </div>
  );
}

/** Loading, error and empty messages shared by every admin list. */
export function StateNote({ kind, children }: { kind: 'loading' | 'error' | 'empty'; children: ReactNode }): React.JSX.Element {
  return <p className={`admin-state admin-state-${kind}`} role={kind === 'error' ? 'alert' : undefined}>{children}</p>;
}
