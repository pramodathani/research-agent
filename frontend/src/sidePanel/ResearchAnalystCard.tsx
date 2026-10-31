import type { ResearchAnalystSummary } from '../api/types';
import { researchAnalystStateWords } from '../utilities/researchAnalystStateWords';
import { SideCard, SideRow } from './SideCard';

/** What the Research Analyst card shows. */
interface ResearchAnalystCardProperties {
  research_analyst: ResearchAnalystSummary | null;
}

/**
 * The Research Analyst's state and its session.
 * @param properties The Research Analyst, or null while it loads.
 * @returns The card.
 */
export function ResearchAnalystCard(properties: ResearchAnalystCardProperties) {
  const research_analyst = properties.research_analyst;
  if (research_analyst === null) {
    return (
      <SideCard cardId="research_analyst" title="Research Analyst">
        <p className="side-empty">Loading…</p>
      </SideCard>
    );
  }
  return (
    <SideCard cardId="research_analyst" title="Research Analyst">
      <SideRow label="Name" value={research_analyst.name} />
      <SideRow label="State" value={researchAnalystStateWords.describe(research_analyst)} valueClassName={researchAnalystStateWords.isWorking(research_analyst.state) ? 'working' : undefined} />
      <SideRow label="Waiting triggers" value={research_analyst.queued} />
      <SideRow label="Exchanges this session" value={research_analyst.exchanges} />
      <SideRow label="Session" value={<span className="mono" title={research_analyst.session_id ?? undefined}>{research_analyst.session_id ?? '—'}</span>} />
    </SideCard>
  );
}
