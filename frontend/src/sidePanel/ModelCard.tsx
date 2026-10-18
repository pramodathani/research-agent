import type { ContextUsage, AnalystSummary } from '../api/types';
import { SideCard, SideRow } from './SideCard';

/** What the model card shows. */
interface ModelCardProperties {
  analyst: AnalystSummary | null;
  usage: ContextUsage | null;
}

/**
 * Which model answers the analyst, and the order its backends are tried in.
 * @param properties The analyst and its latest context snapshot.
 * @returns The card.
 */
export function ModelCard(properties: ModelCardProperties) {
  const analyst = properties.analyst;
  const usage = properties.usage;
  if (analyst === null) {
    return null;
  }
  const answering = analyst.last_model ?? analyst.preferred_model ?? '—';
  return (
    <SideCard cardId="model" title="Model">
      <SideRow label="Answered last" value={answering} />
      {usage !== null && usage.model.length > 0 && <SideRow label="Model" value={<span className="mono">{usage.model}</span>} />}
      <SideRow label="Preferred" value={analyst.preferred_model ?? 'configured order'} />
      {analyst.models.length > 0 && (
        <ol className="side-list">
          {analyst.models.map((line) => (
            <li key={line}>{line.replace(/^\d+\.\s*/, '')}</li>
          ))}
        </ol>
      )}
    </SideCard>
  );
}
