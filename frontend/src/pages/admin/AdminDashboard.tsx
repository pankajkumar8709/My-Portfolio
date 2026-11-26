import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { Achievement, ContactMessage, Project, SkillCategory } from '../../api/types';
import { useStats } from '../../api/hooks';

export function AdminDashboard(): React.JSX.Element {
  const stats = useStats();
  const projects = useQuery({ queryKey: ['admin', 'projects'], queryFn: () => api.get<Project[]>('/admin/projects') });
  const skills = useQuery({ queryKey: ['admin', 'skills'], queryFn: () => api.get<SkillCategory[]>('/admin/skill-categories') });
  const achievements = useQuery({ queryKey: ['admin', 'achievements'], queryFn: () => api.get<Achievement[]>('/admin/achievements') });
  const messages = useQuery({ queryKey: ['admin', 'messages'], queryFn: () => api.get<ContactMessage[]>('/admin/messages') });
  const counts = [projects.data?.length ?? 0, skills.data?.reduce((total, category) => total + category.skills.length, 0) ?? 0, achievements.data?.length ?? 0, messages.data?.filter((item) => !item.is_read).length ?? 0];
  return <><div className="admin-page-heading"><div className="section-label">OVERVIEW</div><h1>Dashboard</h1></div><div className="admin-stat-grid">{['Projects', 'Skills', 'Achievements', 'Unread messages'].map((label, index) => <div className="glass-card admin-stat" key={label}><span>{label}</span><strong>{counts[index]}</strong></div>)}</div>{stats.data && <div className="glass-card admin-streaks"><span>Current streak: {stats.data.current_streak} days</span><span>Longest streak: {stats.data.longest_streak} days</span></div>}<div className="admin-quick-actions">{[['Add project', '/admin/projects'], ['Add skill', '/admin/skills'], ['Add achievement', '/admin/achievements'], ["Log today's activity", '/admin/activity']].map(([label, path]) => <Link to={path} className="button button-secondary" key={path}>{label}</Link>)}</div><section className="admin-list"><h2>Newest messages</h2>{messages.data?.slice(0, 5).map((message) => <article className="glass-card message-row" key={message.id}><strong>{message.name}</strong><span>{message.email}</span><p>{message.message}</p></article>)}</section></>;
}
