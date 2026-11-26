import { useMutation } from '@tanstack/react-query';
import { api } from '../../api/client';

export function AdminSettings(): React.JSX.Element {
  const change = useMutation({ mutationFn: (body: unknown) => api.put('/admin/password', body) });
  const submit = (event: React.FormEvent<HTMLFormElement>): void => { event.preventDefault(); const form = new FormData(event.currentTarget); change.mutate({ current_password: form.get('current_password'), new_password: form.get('new_password') }); };
  const backup = async (): Promise<void> => { const response = await fetch('/api/admin/export', { credentials: 'same-origin' }); if (!response.ok) return; const blob = await response.blob(); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = `portfolio-backup-${new Date().toLocaleDateString('en-CA')}.json`; link.click(); URL.revokeObjectURL(url); };
  return <><div className="admin-page-heading"><h1>Settings</h1></div><form className="glass-card admin-form" onSubmit={submit}><h2>Change password</h2><label>Current password<input type="password" name="current_password" autoComplete="current-password" required /></label><label>New password (at least 12 characters)<input type="password" name="new_password" minLength={12} autoComplete="new-password" required /></label>{change.isSuccess && <p>Password updated.</p>}{change.isError && <p role="alert">Could not update password.</p>}<button className="button button-primary" disabled={change.isPending}>Update password</button></form><section className="settings-backup"><h2>Backup</h2><p>Download a JSON backup of portfolio content.</p><button className="button button-secondary" onClick={() => void backup()}>Download backup</button></section></>;
}
