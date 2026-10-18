import type { AnalystSummary } from '../api/types';
import { SideCard, SideRow } from './SideCard';

/** What the analyst card shows. */
interface AnalystCardProperties {
  analyst: AnalystSummary | null;
}

/**
 * The analyst's state and its session.
 * @param properties The analyst, or null while it loads.
 * @returns The card.
 */
export function AnalystCard(properties: AnalystCardProperties) {
  const analyst = properties.analyst;
  if (analyst === null) {
    return (
      <SideCard cardId="analyst" title="Analyst">
        <p className="side-empty">Loading…</p>
      </SideCard>
    );
  }
  let state = analyst.state;
  if (analyst.paused) {
    state = `${state}, paused`;
  }
  return (
    <SideCard cardId="analyst" title="Analyst">
      <SideRow label="Name" value={analyst.name} />
      <SideRow label="State" value={state} valueClassName={analyst.state === 'idle' ? undefined : 'working'} />
      <SideRow label="Waiting triggers" value={analyst.queued} />
      <SideRow label="Exchanges this session" value={analyst.exchanges} />
      <SideRow label="Session" value={<span className="mono" title={analyst.session_id ?? undefined}>{analyst.session_id ?? '—'}</span>} />
    </SideCard>
  );
}
