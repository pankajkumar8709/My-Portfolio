import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';

interface Row { id: number; title?: string; name?: string; degree?: string; is_visible?: boolean; sort_order?: number; [key: string]: unknown }
const resourceMap: Record<string, string> = { Projects: 'projects', Achievements: 'achievements', Certifications: 'certifications', Education: 'education' };

export function AdminCollection({ title }: { title: string }): React.JSX.Element {
  const resource = resourceMap[title] ?? title.toLowerCase(); const queryClient = useQueryClient(); const queryKey = ['admin', resource];
  const query = useQuery({ queryKey, queryFn: () => api.get<Row[]>(`/admin/${resource}`) });
  const [editing, setEditing] = useState<Row | null>(null); const [creating, setCreating] = useState(false);
  const save = useMutation({ mutationFn: async (row: Row) => row.id ? api.put(`/admin/${resource}/${row.id}`, row) : api.post(`/admin/${resource}`, row), onSuccess: async () => { await queryClient.invalidateQueries({ queryKey }); setEditing(null); setCreating(false); } });
  const remove = useMutation({ mutationFn: (id: number) => api.delete(`/admin/${resource}/${id}`), onSuccess: async () => { await queryClient.invalidateQueries({ queryKey }); } });
  const reorder = useMutation({ mutationFn: (rows: Row[]) => api.put(`/admin/${resource}/reorder`, { ids: rows.map((row) => row.id) }), onSuccess: async () => { await queryClient.invalidateQueries({ queryKey }); } });
  const rows = query.data ?? [];
  const label = (row: Row): string => row.title ?? row.name ?? row.degree ?? `Item ${row.id}`;
  const edit = (row: Row): void => { setEditing(row); setCreating(false); };
  const move = (index: number, direction: -1 | 1): void => {
    const destination = index + direction;
    if (destination < 0 || destination >= rows.length) return;
    const next = [...rows];
    [next[index], next[destination]] = [next[destination], next[index]];
    void reorder.mutateAsync(next);
  };
  const submit = (event: React.FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const initial: Row = editing ? { ...editing } : { id: 0 };
    const text = (key: string): string => String(form.get(key) ?? '');
    const optional = (key: string): string | null => text(key).trim() || null;
    const bool = (key: string): boolean => form.get(key) === 'on';
    let payload: Row;
    if (resource === 'projects') {
      payload = { ...initial, title: text('title'), tagline: text('tagline'), problem: optional('problem'), solution: optional('solution'), how_it_works_md: optional('how_it_works_md'), features: text('features').split('\n').filter(Boolean), challenges: optional('challenges'), results: optional('results'), tech_stack: text('tech_stack').split(',').map((item) => item.trim()).filter(Boolean), github_url: optional('github_url'), live_url: optional('live_url'), demo_video_url: optional('demo_video_url'), cover_image: optional('cover_image'), screenshots: text('screenshots').split('\n').filter(Boolean), status: text('status'), start_date: optional('start_date'), end_date: optional('end_date'), is_featured: bool('is_featured'), is_visible: bool('is_visible'), sort_order: editing?.sort_order ?? rows.length };
    } else if (resource === 'achievements') {
      payload = { ...initial, title: text('title'), description: optional('description'), category: text('category'), date: optional('date'), link_url: optional('link_url'), image_path: optional('image_path'), icon_key: optional('icon_key'), is_featured: bool('is_featured'), is_visible: bool('is_visible'), sort_order: editing?.sort_order ?? rows.length };
    } else if (resource === 'certifications') {
      payload = { ...initial, title: text('title'), issuer: optional('issuer'), issue_date: optional('issue_date'), credential_url: optional('credential_url'), image_path: optional('image_path'), is_visible: bool('is_visible'), sort_order: editing?.sort_order ?? rows.length };
    } else {
      payload = { ...initial, degree: text('degree'), institute: text('institute'), location: text('location'), board_or_university: text('board_or_university'), end_year: Number(text('end_year')), score_text: text('score_text'), sort_order: editing?.sort_order ?? rows.length };
    }
    save.mutate(payload);
  };
  const input = (key: string, labelText: string, value?: unknown, required = false, type = 'text'): React.JSX.Element => <label key={key}>{labelText}<input name={key} type={type} defaultValue={value == null ? '' : String(value)} required={required} /></label>;
  const textarea = (key: string, labelText: string, value?: unknown): React.JSX.Element => <label key={key}>{labelText}<textarea name={key} rows={3} defaultValue={value == null ? '' : Array.isArray(value) ? value.join(key === 'tech_stack' ? ', ' : '\n') : String(value)} /></label>;
  const checkbox = (key: string, labelText: string, checked: boolean): React.JSX.Element => <label className="admin-switch" key={key}><input type="checkbox" name={key} defaultChecked={checked} />{labelText}</label>;
  const form = (row: Row | null): React.JSX.Element => <form onSubmit={submit}>
    {resource === 'projects' && <>{input('title', 'Title', row?.title, true)}{input('tagline', 'Tagline', row?.tagline, true)}{textarea('problem', 'Problem', row?.problem)}{textarea('solution', 'Solution', row?.solution)}{textarea('how_it_works_md', 'How it works (Markdown)', row?.how_it_works_md)}{textarea('features', 'Features (one per line)', row?.features)}{textarea('challenges', 'Challenges and what I learned', row?.challenges)}{textarea('results', 'Results', row?.results)}{input('tech_stack', 'Tech stack (comma-separated)', row?.tech_stack)}{input('github_url', 'GitHub URL', row?.github_url)}{input('live_url', 'Live URL', row?.live_url)}{input('demo_video_url', 'Demo video URL', row?.demo_video_url)}{input('cover_image', 'Cover image path', row?.cover_image)}{textarea('screenshots', 'Screenshot paths (one per line)', row?.screenshots)}<label>Status<select name="status" defaultValue={String(row?.status ?? 'completed')}><option value="completed">Completed</option><option value="in_progress">In progress</option></select></label>{input('start_date', 'Start date', row?.start_date, false, 'date')}{input('end_date', 'End date', row?.end_date, false, 'date')}{checkbox('is_featured', 'Featured', Boolean(row?.is_featured))}{checkbox('is_visible', 'Visible', row?.is_visible !== false)}</>}
    {resource === 'achievements' && <>{input('title', 'Title', row?.title, true)}{textarea('description', 'Description', row?.description)}<label>Category<select name="category" defaultValue={String(row?.category ?? 'other')}>{['hackathon', 'competition', 'academic', 'certification', 'other'].map((category) => <option key={category}>{category}</option>)}</select></label>{input('date', 'Date', row?.date, false, 'date')}{input('link_url', 'Link URL', row?.link_url)}{input('image_path', 'Image path', row?.image_path)}{input('icon_key', 'Icon key', row?.icon_key)}{checkbox('is_featured', 'Featured', Boolean(row?.is_featured))}{checkbox('is_visible', 'Visible', row?.is_visible !== false)}</>}
    {resource === 'certifications' && <>{input('title', 'Title', row?.title, true)}{input('issuer', 'Issuer', row?.issuer)}{input('issue_date', 'Issue date', row?.issue_date, false, 'date')}{input('credential_url', 'Credential URL', row?.credential_url)}{input('image_path', 'Image path', row?.image_path)}{checkbox('is_visible', 'Visible', row?.is_visible !== false)}</>}
    {resource === 'education' && <>{input('degree', 'Degree', row?.degree, true)}{input('institute', 'Institute', row?.institute, true)}{input('location', 'Location', row?.location, true)}{input('board_or_university', 'Board or university', row?.board_or_university, true)}{input('end_year', 'End year', row?.end_year, true, 'number')}{input('score_text', 'Score', row?.score_text, true)}</>}
    <button className="button button-primary" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save'}</button>
  </form>;
  return <><div className="admin-page-heading"><div className="section-label">CONTENT</div><h1>{title}</h1><button className="button button-primary" onClick={() => { setEditing(null); setCreating(true); }}>Add new</button></div>{query.isError && <p role="alert">Could not load this list.</p>}{save.isError && <p role="alert">{save.error instanceof Error ? save.error.message : 'Could not save item'}</p>}<div className="glass-card admin-table-wrap"><table className="admin-table"><thead><tr><th>Name</th><th>Visible</th><th>Order</th><th>Actions</th></tr></thead><tbody>{rows.map((row, index) => <tr key={row.id}><td>{label(row)}</td><td>{typeof row.is_visible === 'boolean' ? <input aria-label={`Visible: ${label(row)}`} type="checkbox" checked={row.is_visible} onChange={(event) => save.mutate({ ...row, is_visible: event.target.checked })} /> : '—'}</td><td><button aria-label={`Move ${label(row)} up`} disabled={index === 0} onClick={() => move(index, -1)}>↑</button><button aria-label={`Move ${label(row)} down`} disabled={index === rows.length - 1} onClick={() => move(index, 1)}>↓</button></td><td><button onClick={() => edit(row)}>Edit</button><button onClick={() => { if (window.confirm(`Delete ${label(row)}?`)) remove.mutate(row.id); }}>Delete</button></td></tr>)}</tbody></table>{rows.length === 0 && <p className="empty-admin">No items yet.</p>}</div>{(editing || creating) && <div className="admin-drawer-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) { setEditing(null); setCreating(false); } }}><aside className="admin-drawer"><button className="drawer-close" aria-label="Close form" onClick={() => { setEditing(null); setCreating(false); }}>×</button><h2>{editing ? `Edit ${label(editing)}` : `Add ${title.slice(0, -1)}`}</h2>{form(editing)}</aside></div>}</>;
}
