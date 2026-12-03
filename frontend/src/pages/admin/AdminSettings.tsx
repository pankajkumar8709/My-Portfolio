import { useMutation } from '@tanstack/react-query';
import { api } from '../../api/client';
import { PageHeading } from '../../components/admin/PageParts';
import { errorMessage, useToast } from '../../components/admin/Toast';

export function AdminSettings(): React.JSX.Element {
  const toast = useToast();
  const change = useMutation({
    mutationFn: (body: unknown) => api.put('/admin/password', body),
    onSuccess: () => toast.success('Password updated'),
    onError: (reason) => toast.error(errorMessage(reason, 'Could not update password')),
  });

  const submit = (event: React.FormEvent<HTMLFormElement>): void => {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    change.mutate(
      { current_password: form.get('current_password'), new_password: form.get('new_password') },
      { onSuccess: () => formElement.reset() },
    );
  };

  const backup = async (): Promise<void> => {
    try {
      const response = await fetch('/api/admin/export', { credentials: 'same-origin' });
      if (!response.ok) throw new Error('Backup request failed');
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement('a');
      link.href = url;
      link.download = `portfolio-backup-${new Date().toLocaleDateString('en-CA')}.json`;
      link.click();
      URL.revokeObjectURL(url);
      toast.success('Backup downloaded');
    } catch (reason) {
      toast.error(errorMessage(reason, 'Could not download backup'));
    }
  };

  return (
    <>
      <PageHeading label="ACCOUNT" title="Settings" />
      <form className="glass-card admin-form" onSubmit={submit}>
        <h2>Change password</h2>
        <label>Current password<input type="password" name="current_password" autoComplete="current-password" required /></label>
        <label>New password (at least 12 characters)<input type="password" name="new_password" minLength={12} autoComplete="new-password" required /></label>
        <div className="admin-form-actions">
          <button className="button button-primary" disabled={change.isPending}>{change.isPending ? 'Updating…' : 'Update password'}</button>
        </div>
      </form>
      <section className="glass-card settings-backup">
        <h2>Backup</h2>
        <p>Download a JSON backup of portfolio content.</p>
        <button className="button button-secondary" onClick={() => void backup()}>Download backup</button>
      </section>
    </>
  );
}
