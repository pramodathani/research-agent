import type { ContextUsage, ResearchAnalystSummary } from '../api/types';
import { SideCard, SideRow } from './SideCard';

/** What the model card shows. */
interface ModelCardProperties {
  research_analyst: ResearchAnalystSummary | null;
  usage: ContextUsage | null;
}

/**
 * Which model answers the Research Analyst, and the order its backends are tried in.
 * @param properties The Research Analyst and its latest context snapshot.
 * @returns The card.
 */
export function ModelCard(properties: ModelCardProperties) {
  const research_analyst = properties.research_analyst;
  const usage = properties.usage;
  if (research_analyst === null) {
    return null;
  }
  const answering = research_analyst.last_model ?? research_analyst.preferred_model ?? '—';
  return (
    <SideCard cardId="model" title="Model">
      <SideRow label="Answered last" value={answering} />
      {usage !== null && usage.model.length > 0 && <SideRow label="Model" value={<span className="mono">{usage.model}</span>} />}
      <SideRow label="Preferred" value={research_analyst.preferred_model ?? 'configured order'} />
      {research_analyst.models.length > 0 && (
        <ol className="side-list">
          {research_analyst.models.map((line) => (
            <li key={line}>{line.replace(/^\d+\.\s*/, '')}</li>
          ))}
        </ol>
      )}
    </SideCard>
  );
}
