import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { ActivitySource, Integration } from '../../api/types';
import { PageHeading, StateNote } from '../../components/admin/PageParts';
import { errorMessage, useToast } from '../../components/admin/Toast';

const NAMES: Record<ActivitySource, string> = { github: 'GitHub', leetcode: 'LeetCode' };
const NOTES: Record<ActivitySource, string> = {
  github: 'Contribution calendar from the GitHub GraphQL API, including private contributions when your GitHub profile setting allows them. Needs GITHUB_TOKEN.',
  leetcode: 'Daily submissions from LeetCode’s public profile data. This is an unofficial API, so a sync can fail if LeetCode changes it. Existing data is kept when that happens.',
};

function formatTime(value: string | null): string {
  return value ? new Date(value).toLocaleString() : 'never';
}

function statLine(item: Integration): string {
  const s = item.stats;
  if (item.source === 'github') {
    return s.contributions == null ? '' : `${s.contributions} contributions (${s.commits} commits, ${s.pull_requests} PRs, ${s.private_contributions} private) in the last 12 months`;
  }
  return s.solved == null ? '' : `${s.solved} solved (${s.easy} easy, ${s.medium} medium, ${s.hard} hard), rank ${s.ranking}`;
}

export function AdminIntegrations(): React.JSX.Element {
  const client = useQueryClient();
  const toast = useToast();
  const query = useQuery({ queryKey: ['admin', 'integrations'], queryFn: () => api.get<Integration[]>('/admin/integrations') });

  const sync = useMutation({
    mutationFn: (source: ActivitySource) => api.post<Integration>(`/admin/integrations/${source}/sync`),
    onSuccess: async (result) => {
      await client.invalidateQueries({ queryKey: ['admin', 'integrations'] });
      await client.invalidateQueries({ queryKey: ['activity'] });
      if (result.ok) toast.success(`${NAMES[result.source]}: ${result.message ?? 'synced'}`);
      else toast.error(`${NAMES[result.source]} sync failed: ${result.message ?? 'unknown error'}`);
    },
    onError: (reason) => toast.error(errorMessage(reason, 'Could not start sync')),
  });

  return (
    <>
      <PageHeading label="TRACKING" title="Integrations" />
      <p className="muted">Activity on the site comes only from GitHub and LeetCode. It syncs automatically on a schedule, and you can sync now here.</p>
      {query.isPending && <StateNote kind="loading">Loading integrations…</StateNote>}
      {query.isError && <StateNote kind="error">Could not load integrations.</StateNote>}
      <div className="integration-list">
        {query.data?.map((item) => (
          <section className="glass-card integration-card" key={item.source}>
            <header>
              <div>
                <h2>{NAMES[item.source]}</h2>
                <span className="muted">{item.configured ? `@${item.username}` : 'No username configured'}</span>
              </div>
              <span className={`integration-badge ${item.ok === null ? 'idle' : item.ok ? 'ok' : 'bad'}`}>
                {item.ok === null ? 'not synced yet' : item.ok ? 'working' : 'last sync failed'}
              </span>
            </header>
            <p>{NOTES[item.source]}</p>
            <dl className="integration-facts">
              <div><dt>Last attempt</dt><dd>{formatTime(item.last_attempt_at)}</dd></div>
              <div><dt>Last success</dt><dd>{formatTime(item.last_success_at)}</dd></div>
              <div><dt>Active days stored</dt><dd>{item.active_days}</dd></div>
            </dl>
            {statLine(item) && <p className="muted">{statLine(item)}</p>}
            {item.ok === false && item.message && <p role="alert" className="integration-error">{item.message}</p>}
            <button className="button button-primary" disabled={sync.isPending || !item.configured} onClick={() => sync.mutate(item.source)}>
              {sync.isPending && sync.variables === item.source ? 'Syncing…' : `Sync ${NAMES[item.source]} now`}
            </button>
          </section>
        ))}
      </div>
    </>
  );
}