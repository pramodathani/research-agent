import { useEffect } from 'react';

import { apiClient } from '../api/apiClient';
import type { AgentEvent, AnalystSummary } from '../api/types';
import { usePolled } from '../hooks/usePolled';
import { ContextCard } from './ContextCard';
import { AnalystCard } from './AnalystCard';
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
  analystName: string;
  analyst: AnalystSummary | null;
  events: AgentEvent[];
}

/**
 * The column of cards beside the chat, as in Claude Code: the analyst, its model, its context window, the tools and the files it sent.
 * @param properties The analyst's name, its summary and today's events for it.
 * @returns The panel.
 */
export function SidePanel(properties: SidePanelProperties) {
  const analystName = properties.analystName;
  const context = usePolled(() => apiClient.analystContext(analystName), CONTEXT_REFRESH_MILLISECONDS, analystName);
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
    <aside className="side-panel" aria-label="Analyst details">
      <div className="sheet-handle" aria-hidden="true" />
      <AnalystCard analyst={properties.analyst} />
      <ModelCard analyst={properties.analyst} usage={usage} />
      <ContextCard usage={usage} error={context.error} />
      <ToolsCard tools={context.data?.tools ?? []} servers={servers.data?.servers ?? null} />
      <OutputsCard analystName={analystName} events={properties.events} />
    </aside>
  );
}
