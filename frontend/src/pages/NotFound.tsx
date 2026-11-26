import { Link } from 'react-router-dom';

export function NotFound(): React.JSX.Element {
  return (
    <main className="not-found-page container">
      <div className="not-found-terminal">
        {/* titlebar */}
        <div className="terminal-titlebar">
          <span className="term-btn close" />
          <span className="term-btn min" />
          <span className="term-btn max" />
          <span className="terminal-title">bash</span>
        </div>

        <div className="not-found-body">
          <div className="term-line" style={{ marginBottom: '4px' }}>
            <span className="term-host">pankaj</span>
            <span className="term-sep">@portfolio</span>
            <span className="term-sep">:</span>
            <span className="term-prompt">~</span>
            <span className="term-sep"> $ </span>
            <span className="nf-cmd">cd {typeof window !== 'undefined' ? window.location.pathname : '/404'}</span>
          </div>

          <div className="term-line">
            <span className="nf-err">
              bash: cd: {typeof window !== 'undefined' ? window.location.pathname : '/404'}: No such file or directory
            </span>
          </div>

          <div className="term-blank" />

          <div className="term-line">
            <span className="nf-muted">exit code</span>
            <span className="nf-code"> 404</span>
          </div>

          <div className="term-blank" />

          <div className="term-line" style={{ marginTop: '8px' }}>
            <span className="term-host">pankaj</span>
            <span className="term-sep">@portfolio</span>
            <span className="term-sep">:</span>
            <span className="term-prompt">~</span>
            <span className="term-sep"> $ </span>
            <Link to="/" className="term-cmd" style={{ color: 'var(--accent)', textDecoration: 'underline' }}>
              cd ~/home
            </Link>
          </div>
        </div>
      </div>
    </main>
  );
}
