import { useEffect } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { AdminUser, ContactMessage } from '../../api/types';
import { ToastProvider } from './Toast';

const items = [
  ['Dashboard', '/admin'],
  ['Profile', '/admin/profile'],
  ['Skills', '/admin/skills'],
  ['Projects', '/admin/projects'],
  ['Achievements', '/admin/achievements'],
  ['Certifications', '/admin/certifications'],
  ['Experience', '/admin/experience'],
  ['Education', '/admin/education'],
  ['Integrations', '/admin/integrations'],
  ['Messages', '/admin/messages'],
  ['Settings', '/admin/settings'],
];

export function AdminLayout(): React.JSX.Element {
  const navigate = useNavigate();
  const user = useQuery({ queryKey: ['admin', 'me'], queryFn: () => api.get<AdminUser>('/admin/me'), retry: false });
  const messages = useQuery({
    queryKey: ['admin', 'messages'],
    queryFn: () => api.get<ContactMessage[]>('/admin/messages'),
    enabled: user.isSuccess,
  });

  useEffect(() => {
    if (user.isError) navigate('/admin/login', { replace: true });
  }, [user.isError, navigate]);

  useEffect(() => {
    document.querySelector('meta[name="robots"]')?.remove();
    const meta = document.createElement('meta');
    meta.name = 'robots';
    meta.content = 'noindex';
    document.head.append(meta);
    return () => meta.remove();
  }, []);

  const logout = async (): Promise<void> => {
    try { await api.post('/admin/logout'); } finally { navigate('/admin/login'); }
  };

  if (user.isPending) return <div className="admin-loading">Checking admin session…</div>;
  if (user.isError) return <></>;

  const unread = messages.data?.filter((message) => !message.is_read).length ?? 0;
  return (
    <ToastProvider>
      <div className="admin-layout">
        <aside className="admin-sidebar">
          <strong>Portfolio Admin</strong>
          <nav aria-label="Admin navigation">
            {items.map(([label, path]) => (
              <NavLink to={path} end={path === '/admin'} key={path}>
                {label}
                {path === '/admin/messages' && unread > 0 && <span className="unread-badge">{unread}</span>}
              </NavLink>
            ))}
          </nav>
          <a className="button button-secondary" href="/" target="_blank" rel="noopener noreferrer">View site ↗</a>
          <button className="button button-secondary" onClick={() => void logout()}>Log out</button>
        </aside>
        <main className="admin-content"><Outlet /></main>
      </div>
    </ToastProvider>
  );
}
