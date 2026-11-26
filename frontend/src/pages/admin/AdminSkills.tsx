import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { SkillCategory } from '../../api/types';

interface SkillDraft { id?: number; category_id: number; name: string; icon_key: string | null; level: number | null; is_visible: boolean; sort_order: number }
interface CategoryDraft { id?: number; name: string; sort_order: number }
const ICONS = ['python', 'c', 'java', 'javascript', 'typescript', 'react', 'nextdotjs', 'fastapi', 'flask', 'html5', 'css3', 'tailwindcss', 'git', 'github', 'sqlite', 'postgresql', 'supabase', 'docker', 'kotlin', 'pandas', 'numpy', 'scikitlearn', 'gemini'];

export function AdminSkills(): React.JSX.Element {
  const client = useQueryClient(); const key = ['admin', 'skill-categories'];
  const categories = useQuery({ queryKey: key, queryFn: () => api.get<SkillCategory[]>('/admin/skill-categories') });
  const [categoryDraft, setCategoryDraft] = useState<CategoryDraft | null>(null);
  const [skillDraft, setSkillDraft] = useState<SkillDraft | null>(null);
  const [busy, setBusy] = useState(false); const [error, setError] = useState<string | null>(null);
  const refresh = async (): Promise<void> => { await client.invalidateQueries({ queryKey: key }); await client.invalidateQueries({ queryKey: ['skills'] }); };
  const saveCategory = async (event: React.FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault(); if (!categoryDraft) return; setBusy(true); setError(null);
    try { if (categoryDraft.id) await api.put(`/admin/skill-categories/${categoryDraft.id}`, categoryDraft); else await api.post('/admin/skill-categories', categoryDraft); await refresh(); setCategoryDraft(null); }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not save category'); } finally { setBusy(false); }
  };
  const saveSkill = async (event: React.FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault(); if (!skillDraft) return; const form = new FormData(event.currentTarget);
    const draft: SkillDraft = { id: skillDraft.id, category_id: Number(form.get('category_id')), name: String(form.get('name')), icon_key: String(form.get('icon_key') ?? '') || null, level: form.get('level') ? Number(form.get('level')) : null, is_visible: form.get('is_visible') === 'on', sort_order: skillDraft.sort_order };
    setBusy(true); setError(null);
    try { if (draft.id) await api.put(`/admin/skills/${draft.id}`, draft); else await api.post('/admin/skills', draft); await refresh(); setSkillDraft(null); }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not save skill'); } finally { setBusy(false); }
  };
  const remove = async (resource: 'skill-categories' | 'skills', id: number, label: string): Promise<void> => {
    if (!window.confirm(`Delete ${label}${resource === 'skill-categories' ? ' and all of its skills' : ''}?`)) return;
    try { await api.delete(`/admin/${resource}/${id}`); await refresh(); } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not delete item'); }
  };
  const reorder = async (items: Array<{ id: number }>, index: number, direction: -1 | 1, resource: string): Promise<void> => {
    const target = index + direction; if (target < 0 || target >= items.length) return;
    const next = [...items]; [next[index], next[target]] = [next[target], next[index]];
    try { await api.put(`/admin/${resource}/reorder`, { ids: next.map((item) => item.id) }); await refresh(); } catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not update order'); }
  };
  return <><div className="admin-page-heading"><div><div className="section-label">CONTENT</div><h1>Skills</h1></div><button className="button button-primary" onClick={() => setCategoryDraft({ name: '', sort_order: categories.data?.length ?? 0 })}>Add category</button></div>{error && <p role="alert">{error}</p>}{categories.data?.map((category, index) => <section className="glass-card admin-skill-category" key={category.id}><header><h2>{category.name}</h2><div><button aria-label={`Move ${category.name} up`} disabled={index === 0} onClick={() => void reorder(categories.data ?? [], index, -1, 'skill-categories')}>↑</button><button aria-label={`Move ${category.name} down`} disabled={index === (categories.data?.length ?? 1) - 1} onClick={() => void reorder(categories.data ?? [], index, 1, 'skill-categories')}>↓</button><button onClick={() => setCategoryDraft({ id: category.id, name: category.name, sort_order: category.sort_order })}>Rename</button><button onClick={() => void remove('skill-categories', category.id, category.name)}>Delete</button><button className="button button-secondary" onClick={() => setSkillDraft({ category_id: category.id, name: '', icon_key: null, level: null, is_visible: true, sort_order: category.skills.length })}>Add skill</button></div></header><div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>Skill</th><th>Icon</th><th>Level</th><th>Visible</th><th>Actions</th></tr></thead><tbody>{category.skills.map((skill, skillIndex) => <tr key={skill.id}><td>{skill.name}</td><td>{skill.icon_key ?? 'Fallback'}</td><td>{skill.level ?? '—'}</td><td>{skill.is_visible ? 'Yes' : 'No'}</td><td><button onClick={() => setSkillDraft({ id: skill.id, category_id: category.id, name: skill.name, icon_key: skill.icon_key, level: skill.level, is_visible: skill.is_visible, sort_order: skill.sort_order })}>Edit</button><button aria-label={`Move ${skill.name} up`} disabled={skillIndex === 0} onClick={() => void reorder(category.skills, skillIndex, -1, 'skills')}>↑</button><button onClick={() => void remove('skills', skill.id, skill.name)}>Delete</button></td></tr>)}</tbody></table></div></section>)}{categoryDraft && <div className="admin-drawer-backdrop"><aside className="admin-drawer"><button className="drawer-close" aria-label="Close" onClick={() => setCategoryDraft(null)}>×</button><h2>{categoryDraft.id ? 'Rename category' : 'Add category'}</h2><form onSubmit={(event) => void saveCategory(event)}><label>Category name<input value={categoryDraft.name} onChange={(event) => setCategoryDraft({ ...categoryDraft, name: event.target.value })} required /></label><button className="button button-primary" disabled={busy}>Save category</button></form></aside></div>}{skillDraft && <div className="admin-drawer-backdrop"><aside className="admin-drawer"><button className="drawer-close" aria-label="Close" onClick={() => setSkillDraft(null)}>×</button><h2>{skillDraft.id ? 'Edit skill' : 'Add skill'}</h2><form onSubmit={(event) => void saveSkill(event)}><label>Category<select name="category_id" defaultValue={skillDraft.category_id}>{categories.data?.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><label>Name<input name="name" defaultValue={skillDraft.name} required /></label><label>Icon key<select name="icon_key" defaultValue={skillDraft.icon_key ?? ''}><option value="">None</option>{ICONS.map((icon) => <option key={icon}>{icon}</option>)}</select></label><label>Level<select name="level" defaultValue={skillDraft.level ?? ''}><option value="">None</option>{[1, 2, 3, 4, 5].map((level) => <option key={level}>{level}</option>)}</select></label><label className="admin-switch"><input type="checkbox" name="is_visible" defaultChecked={skillDraft.is_visible} /> Visible</label><button className="button button-primary" disabled={busy}>Save skill</button></form></aside></div>}</>;
}
