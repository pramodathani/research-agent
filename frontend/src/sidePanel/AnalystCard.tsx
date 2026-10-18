import type { AnalystSummary } from '../api/types';
import { analystStateWords } from '../utilities/analystStateWords';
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
  return (
    <SideCard cardId="analyst" title="Analyst">
      <SideRow label="Name" value={analyst.name} />
      <SideRow label="State" value={analystStateWords.describe(analyst)} valueClassName={analystStateWords.isWorking(analyst.state) ? 'working' : undefined} />
      <SideRow label="Waiting triggers" value={analyst.queued} />
      <SideRow label="Exchanges this session" value={analyst.exchanges} />
      <SideRow label="Session" value={<span className="mono" title={analyst.session_id ?? undefined}>{analyst.session_id ?? '—'}</span>} />
    </SideCard>
  );
}
