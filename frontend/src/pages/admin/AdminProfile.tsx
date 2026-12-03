import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { Profile } from '../../api/types';
import { ImageUpload } from '../../components/admin/ImageUpload';
import { PageHeading, StateNote } from '../../components/admin/PageParts';
import { errorMessage, useToast } from '../../components/admin/Toast';

const TEXT_FIELDS: Array<[keyof Profile, string]> = [
  ['full_name', 'Full name'],
  ['headline', 'Headline'],
  ['subheadline', 'Subheadline'],
  ['email', 'Email'],
  ['location', 'Location'],
  ['github_url', 'GitHub URL'],
  ['linkedin_url', 'LinkedIn URL'],
  ['meta_title', 'Meta title'],
  ['meta_description', 'Meta description'],
];

export function AdminProfile(): React.JSX.Element {
  const client = useQueryClient();
  const toast = useToast();
  const query = useQuery({ queryKey: ['admin', 'profile'], queryFn: () => api.get<Profile>('/admin/profile') });
  const save = useMutation({
    mutationFn: (payload: Record<string, unknown>) => api.put('/admin/profile', payload),
    onSuccess: async () => {
      await client.invalidateQueries({ queryKey: ['admin', 'profile'] });
      await client.invalidateQueries({ queryKey: ['profile'] });
      toast.success('Profile saved');
    },
    onError: (reason) => toast.error(errorMessage(reason, 'Could not save profile')),
  });

  const submit = (event: React.FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const value = (key: string): string => String(form.get(key) ?? '');
    save.mutate({
      full_name: value('full_name'),
      headline: value('headline'),
      subheadline: value('subheadline'),
      typed_titles: value('typed_titles').split('\n').map((line) => line.trim()).filter(Boolean),
      about_md: value('about_md'),
      email: value('email'),
      location: value('location'),
      github_url: value('github_url'),
      linkedin_url: value('linkedin_url'),
      photo_path: value('photo_path') || null,
      resume_path: value('resume_path') || null,
      open_to_work: form.get('open_to_work') === 'on',
      meta_title: value('meta_title'),
      meta_description: value('meta_description'),
    });
  };

  if (query.isPending) return <><PageHeading label="CONTENT" title="Profile" /><StateNote kind="loading">Loading profile…</StateNote></>;
  if (!query.data) return <><PageHeading label="CONTENT" title="Profile" /><StateNote kind="error">Could not load profile.</StateNote></>;
  const data = query.data;

  return (
    <>
      <PageHeading label="CONTENT" title="Profile" />
      <form className="glass-card admin-form" onSubmit={submit}>
        {TEXT_FIELDS.map(([key, label]) => (
          <label key={key}>{label}<input name={key} defaultValue={String(data[key] ?? '')} /></label>
        ))}
        <ImageUpload label="Profile photo" kind="image" name="photo_path" initialPath={data.photo_path} />
        <ImageUpload label="Resume (PDF)" kind="resume" name="resume_path" initialPath={data.resume_path} />
        <label>Typed titles (one per line)<textarea name="typed_titles" rows={4} defaultValue={data.typed_titles.join('\n')} /></label>
        <label>About (Markdown)<textarea name="about_md" rows={8} defaultValue={data.about_md} /></label>
        <label className="admin-switch"><input type="checkbox" name="open_to_work" defaultChecked={data.open_to_work} /> Open to work</label>
        <div className="admin-form-actions">
          <button className="button button-primary" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save profile'}</button>
        </div>
      </form>
    </>
  );
}
