import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { ContactMessage } from '../../api/types';

export function AdminMessages(): React.JSX.Element {
  const client = useQueryClient(); const query = useQuery({ queryKey: ['admin', 'messages'], queryFn: () => api.get<ContactMessage[]>('/admin/messages') });
  const update = useMutation({ mutationFn: ({ id, remove }: { id: number; remove: boolean }) => remove ? api.delete(`/admin/messages/${id}`) : api.put(`/admin/messages/${id}/read`, {}), onSuccess: async () => { await client.invalidateQueries({ queryKey: ['admin', 'messages'] }); } });
  return <><div className="admin-page-heading"><h1>Messages</h1></div><div className="admin-message-list">{query.data?.map((message) => <article className={`glass-card admin-message${message.is_read ? '' : ' unread'}`} key={message.id}><div className="message-meta"><strong>{message.name}</strong><a href={`mailto:${message.email}`}>{message.email}</a><time>{new Date(message.created_at).toLocaleString()}</time></div><p>{message.message}</p><div className="message-controls">{!message.is_read && <button className="button button-secondary" onClick={() => update.mutate({ id: message.id, remove: false })}>Mark as read</button>}<button className="button button-secondary" onClick={() => { if (window.confirm(`Delete message from ${message.name}?`)) update.mutate({ id: message.id, remove: true }); }}>Delete</button></div></article>)}</div></>;
}
