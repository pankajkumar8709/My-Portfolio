import { useProfile } from '../../api/hooks';

export function Footer(): React.JSX.Element {
  const { data } = useProfile();
  const year     = new Date().getFullYear();

  return (
    <footer className="footer">
      <div className="container footer-inner">
        <span>
          <span style={{ color: 'var(--accent)' }}>~</span>
          {' '}© {year} {data?.full_name ?? 'Pankaj Kumar Mahto'}
        </span>

        <div className="footer-links">
          {data?.github_url && (
            <a href={data.github_url} target="_blank" rel="noopener noreferrer">
              github
            </a>
          )}
          {data?.linkedin_url && (
            <a href={data.linkedin_url} target="_blank" rel="noopener noreferrer">
              linkedin
            </a>
          )}
          {data?.email && (
            <a href={`mailto:${data.email}`}>
              {data.email}
            </a>
          )}
        </div>
      </div>
    </footer>
  );
}
