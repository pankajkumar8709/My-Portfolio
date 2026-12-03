import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { ContactMessage } from '../../api/types';
import { PageHeading, StateNote } from '../../components/admin/PageParts';
import { errorMessage, useToast } from '../../components/admin/Toast';

export function AdminMessages(): React.JSX.Element {
  const client = useQueryClient();
  const toast = useToast();
  const query = useQuery({ queryKey: ['admin', 'messages'], queryFn: () => api.get<ContactMessage[]>('/admin/messages') });
  const update = useMutation({
    mutationFn: ({ id, remove }: { id: number; remove: boolean }) =>
      remove ? api.delete(`/admin/messages/${id}`) : api.put(`/admin/messages/${id}/read`, {}),
    onSuccess: async (_data, { remove }) => {
      await client.invalidateQueries({ queryKey: ['admin', 'messages'] });
      toast.success(remove ? 'Message deleted' : 'Marked as read');
    },
    onError: (reason) => toast.error(errorMessage(reason, 'Could not update message')),
  });

  return (
    <>
      <PageHeading label="INBOX" title="Messages" />
      {query.isPending && <StateNote kind="loading">Loading messages…</StateNote>}
      {query.isError && <StateNote kind="error">Could not load messages.</StateNote>}
      {query.data?.length === 0 && <StateNote kind="empty">No messages yet.</StateNote>}
      <div className="admin-message-list">
        {query.data?.map((message) => (
          <article className={`glass-card admin-message${message.is_read ? '' : ' unread'}`} key={message.id}>
            <div className="message-meta">
              <strong>{message.name}</strong>
              <a href={`mailto:${message.email}`}>{message.email}</a>
              <time>{new Date(message.created_at).toLocaleString()}</time>
            </div>
            <p>{message.message}</p>
            <div className="message-controls">
              {!message.is_read && (
                <button className="button button-secondary" disabled={update.isPending} onClick={() => update.mutate({ id: message.id, remove: false })}>Mark as read</button>
              )}
              <button
                className="button button-secondary"
                disabled={update.isPending}
                onClick={() => { if (window.confirm(`Delete message from ${message.name}?`)) update.mutate({ id: message.id, remove: true }); }}
              >Delete</button>
            </div>
          </article>
        ))}
      </div>
    </>
  );
}
