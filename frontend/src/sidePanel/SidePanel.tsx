import { useEffect } from 'react';

import { apiClient } from '../api/apiClient';
import type { AgentEvent, ResearchAnalystSummary } from '../api/types';
import { usePolled } from '../hooks/usePolled';
import { ContextCard } from './ContextCard';
import { ResearchAnalystCard } from './ResearchAnalystCard';
import { ModelCard } from './ModelCard';
import { OutputsCard } from './OutputsCard';
import { ToolsCard } from './ToolsCard';

const CONTEXT_REFRESH_MILLISECONDS = 20000;
const SERVERS_REFRESH_MILLISECONDS = 60000;
const CONTEXT_CHANGING_KINDS = new Set([
  'turn_finished',
  'context_compressed',
  'session_started',
  'backend_switch',
]);

/** What the side panel shows. */
interface SidePanelProperties {
  researchAnalystName: string;
  research_analyst: ResearchAnalystSummary | null;
  events: AgentEvent[];
}

/**
 * The column of cards beside the chat, as in Claude Code: the Research Analyst, its model, its context window, the tools and the files it sent.
 * @param properties The Research Analyst's name, its summary and today's events for it.
 * @returns The panel.
 */
export function SidePanel(properties: SidePanelProperties) {
  const researchAnalystName = properties.researchAnalystName;
  const context = usePolled(() => apiClient.researchAnalystContext(researchAnalystName), CONTEXT_REFRESH_MILLISECONDS, researchAnalystName);
  const servers = usePolled(() => apiClient.mcpServers(), SERVERS_REFRESH_MILLISECONDS);
  const lastEvent = properties.events.length > 0 ? properties.events[properties.events.length - 1] : null;
  const refreshContext = context.refresh;

  useEffect(() => {
    if (lastEvent !== null && CONTEXT_CHANGING_KINDS.has(lastEvent.kind)) {
      refreshContext();
    }
  }, [
    lastEvent,
    refreshContext,
  ]);

  const usage = context.data?.usage ?? null;
  return (
    <aside className="side-panel" aria-label="Research Analyst details">
      <div className="sheet-handle" aria-hidden="true" />
      <ResearchAnalystCard research_analyst={properties.research_analyst} />
      <ModelCard research_analyst={properties.research_analyst} usage={usage} />
      <ContextCard usage={usage} error={context.error} />
      <ToolsCard tools={context.data?.tools ?? []} servers={servers.data?.servers ?? null} />
      <OutputsCard researchAnalystName={researchAnalystName} events={properties.events} />
    </aside>
  );
}
