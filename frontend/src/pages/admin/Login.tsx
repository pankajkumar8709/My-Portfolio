import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { api, ApiError } from '../../api/client';
import type { AdminUser } from '../../api/types';

export function Login(): React.JSX.Element {
  const navigate = useNavigate(); const [error, setError] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const submit = async (event: React.FormEvent<HTMLFormElement>): Promise<void> => { event.preventDefault(); setError(null); setBusy(true); const form = new FormData(event.currentTarget); try { await api.post<AdminUser>('/admin/login', { username: String(form.get('username') ?? ''), password: String(form.get('password') ?? '') }); navigate('/admin'); } catch (reason) { setError(reason instanceof ApiError ? reason.message : 'Could not sign in'); } finally { setBusy(false); } };
  return <main className="admin-login"><form className="glass-card admin-login-card" onSubmit={(event) => void submit(event)}><div className="section-label">OWNER ACCESS</div><h1>Welcome back</h1><label>Username<input name="username" autoComplete="username" required /></label><label>Password<input name="password" type="password" autoComplete="current-password" required /></label>{error && <p role="alert">{error}</p>}<button className="button button-primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}</button></form></main>;
}
