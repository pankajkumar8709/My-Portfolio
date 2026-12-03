import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { Achievement, ContactMessage, Project, SkillCategory } from '../../api/types';
import { PageHeading, StateNote } from '../../components/admin/PageParts';

const QUICK_ACTIONS: Array<[string, string]> = [
  ['Add project', '/admin/projects'],
  ['Add skill', '/admin/skills'],
  ['Add achievement', '/admin/achievements'],
  ['Sync GitHub and LeetCode', '/admin/integrations'],
];

export function AdminDashboard(): React.JSX.Element {
  const projects = useQuery({ queryKey: ['admin', 'projects'], queryFn: () => api.get<Project[]>('/admin/projects') });
  const skills = useQuery({ queryKey: ['admin', 'skill-categories'], queryFn: () => api.get<SkillCategory[]>('/admin/skill-categories') });
  const achievements = useQuery({ queryKey: ['admin', 'achievements'], queryFn: () => api.get<Achievement[]>('/admin/achievements') });
  const messages = useQuery({ queryKey: ['admin', 'messages'], queryFn: () => api.get<ContactMessage[]>('/admin/messages') });

  const counts: Array<[string, number]> = [
    ['Projects', projects.data?.length ?? 0],
    ['Skills', skills.data?.reduce((total, category) => total + category.skills.length, 0) ?? 0],
    ['Achievements', achievements.data?.length ?? 0],
    ['Unread messages', messages.data?.filter((item) => !item.is_read).length ?? 0],
  ];
  const failed = [projects, skills, achievements, messages].some((query) => query.isError);

  return (
    <>
      <PageHeading label="OVERVIEW" title="Dashboard" />
      {failed && <StateNote kind="error">Some dashboard data could not be loaded.</StateNote>}
      <div className="admin-stat-grid">
        {counts.map(([label, value]) => (
          <div className="glass-card admin-stat" key={label}><span>{label}</span><strong>{value}</strong></div>
        ))}
      </div>
      <div className="glass-card admin-quick-actions">
        {QUICK_ACTIONS.map(([label, path]) => <Link to={path} className="button button-secondary" key={path}>{label}</Link>)}
      </div>
      <section className="admin-list">
        <h2>Newest messages</h2>
        {messages.data?.length === 0 && <StateNote kind="empty">No messages yet.</StateNote>}
        {messages.data?.slice(0, 5).map((message) => (
          <article className="glass-card message-row" key={message.id}>
            <strong>{message.name}</strong> <span>{message.email}</span>
            <p>{message.message}</p>
          </article>
        ))}
      </section>
    </>
  );
}
