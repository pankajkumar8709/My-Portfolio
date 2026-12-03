import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { Profile } from '../../api/types';
import { errorMessage, useToast } from '../../components/admin/Toast';
import { AdminCollection } from './AdminCollection';

function SectionSwitch(): React.JSX.Element {
  const client = useQueryClient();
  const toast = useToast();
  const profile = useQuery({ queryKey: ['admin', 'profile'], queryFn: () => api.get<Profile>('/admin/profile') });
  const entries = useQuery({ queryKey: ['admin', 'experience'], queryFn: () => api.get<Array<{ is_visible: boolean }>>('/admin/experience') });
  const toggle = useMutation({
    mutationFn: (visible: boolean) => api.put<{ visible: boolean }>('/admin/sections/experience', { visible }),
    onSuccess: async ({ visible }) => {
      await client.invalidateQueries({ queryKey: ['admin', 'profile'] });
      await client.invalidateQueries({ queryKey: ['profile'] });
      await client.invalidateQueries({ queryKey: ['experience'] });
      toast.success(visible ? 'Experience section is now shown on the site' : 'Experience section is now hidden');
    },
    onError: (reason) => toast.error(errorMessage(reason, 'Could not change the section')),
  });

  const on = Boolean(profile.data?.show_experience);
  const visibleEntries = entries.data?.filter((item) => item.is_visible).length ?? 0;
  let status = on ? 'Visitors can see this section.' : 'Hidden from visitors. Entries you add stay private until you switch it on.';
  if (on && visibleEntries === 0) status = 'Switched on, but no visible entries yet, so visitors still see nothing.';

  return (
    <div className={`section-switch ${on ? 'is-on' : 'is-off'}`}>
      <div>
        <strong>Show Experience section on the site <span className="switch-state">{on ? 'ON' : 'OFF'}</span></strong>
        <p>{status}</p>
      </div>
      <button className={`button ${on ? 'button-secondary' : 'button-primary'}`} disabled={profile.isPending || toggle.isPending}
        onClick={() => toggle.mutate(!on)}>
        {toggle.isPending ? 'Saving…' : on ? 'Hide section' : 'Show section'}
      </button>
    </div>
  );
}

export function AdminExperience(): React.JSX.Element {
  return <AdminCollection title="Experience" intro={<SectionSwitch />} />;
}