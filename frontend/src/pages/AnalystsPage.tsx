import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router';

import { apiClient } from '../api/apiClient';
import type { AgentEvent, AnalystSummary } from '../api/types';
import { useLiveEvents } from '../hooks/useLiveEvents';
import { useAnalysts } from '../layout/analystsContext';
import { selectedAnalystStore } from '../layout/selectedAnalystStore';
import { eventDescriber } from '../utilities/eventDescriber';
import { formatter } from '../utilities/formatter';

const HIDDEN_KINDS = new Set([
  'model_usage',
  'rate_limit',
  'turn_finished',
]);

/**
 * The home page: one card per analyst with its state, models, last activity and controls.
 * @returns The page.
 */
export function AnalystsPage() {
  const analysts = useAnalysts();
  const events = useLiveEvents();
  const [notice, setNotice] = useState<string | null>(null);

  const lastEventByAnalyst = useMemo(() => {
    const latest = new Map<string, AgentEvent>();
    for (const event of events) {
      if (event.analyst !== null && !HIDDEN_KINDS.has(event.kind)) {
        latest.set(event.analyst, event);
      }
    }
    return latest;
  }, [
    events,
  ]);

  /**
   * Pauses or resumes an analyst.
   * @param analyst The analyst.
   */
  async function togglePause(analyst: AnalystSummary): Promise<void> {
    try {
      if (analyst.paused) {
        await apiClient.resume(analyst.name);
      } else {
        await apiClient.pause(analyst.name);
      }
      analysts.refresh();
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : String(failure));
    }
  }

  if (analysts.document === null) {
    return <p className="muted">{analysts.error ?? 'Loading the analysts…'}</p>;
  }

  return (
    <div className="page">
      <div className="page-header">
        <h1>Analysts</h1>
        <p className="muted">Each analyst is its own agent with its own persona, models, schedule and memory.</p>
      </div>
      {notice !== null && (
        <div className="notice" role="status">
          <pre>{notice}</pre>
          <button type="button" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}
      <div className="analyst-grid">
        {analysts.document.analysts.map((analyst) => (
          <AnalystCard
            key={analyst.name}
            analyst={analyst}
            lastEvent={lastEventByAnalyst.get(analyst.name) ?? null}
            onTogglePause={() => togglePause(analyst)}
          />
        ))}
      </div>
    </div>
  );
}

/** What one analyst card shows. */
interface AnalystCardProperties {
  analyst: AnalystSummary;
  lastEvent: AgentEvent | null;
  onTogglePause: () => void;
}

/**
 * One analyst's card.
 * @param properties The analyst and its controls.
 * @returns The card.
 */
function AnalystCard(properties: AnalystCardProperties) {
  const navigate = useNavigate();
  const analyst = properties.analyst;
  const busy = analyst.state !== 'idle';
  const lastEvent = properties.lastEvent;

  /** Opens the chat with this analyst. */
  function openChat(): void {
    selectedAnalystStore.choose(analyst.name);
    navigate('/chat');
  }

  return (
    <article className={busy ? 'analyst-card busy' : 'analyst-card'}>
      <header className="analyst-card-header">
        <h2>{analyst.name}</h2>
        <span className={`state-badge state-${analyst.state}`}>{analyst.state}</span>
        {analyst.paused && <span className="state-badge paused">paused</span>}
        {analyst.queued > 0 && <span className="muted small">{analyst.queued} waiting</span>}
      </header>
      <div className="analyst-models">
        <span className="muted small">Models, in the order tried</span>
        {analyst.models.length === 0 && <span className="small">No model: commands only</span>}
        {analyst.models.map((line) => (
          <span key={line} className="mono">
            {line}
          </span>
        ))}
      </div>
      <div className="small muted">
        Session <span className="mono">{analyst.session_id ?? '—'}</span>, {analyst.exchanges} {analyst.exchanges === 1 ? 'exchange' : 'exchanges'}
      </div>
      <div className="analyst-last-event small">
        {lastEvent === null ? (
          <span className="muted">Nothing since this page opened.</span>
        ) : (
          <>
            <span className="mono muted">{formatter.time(lastEvent.created_at)}</span> {eventDescriber.describe(lastEvent).title}
          </>
        )}
      </div>
      <footer className="analyst-card-buttons">
        <button className="primary" type="button" onClick={openChat}>
          Chat
        </button>
        <button type="button" onClick={properties.onTogglePause}>
          {analyst.paused ? 'Resume' : 'Pause'}
        </button>
      </footer>
    </article>
  );
}
