import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router';

import { apiClient } from '../api/apiClient';
import type { AgentEvent, DeskSummary } from '../api/types';
import { useLiveEvents } from '../hooks/useLiveEvents';
import { useDesks } from '../layout/desksContext';
import { selectedDeskStore } from '../layout/selectedDeskStore';
import { eventDescriber } from '../utilities/eventDescriber';
import { formatter } from '../utilities/formatter';

const HIDDEN_KINDS = new Set([
  'model_usage',
  'rate_limit',
  'turn_finished',
]);

/**
 * The home page: one card per desk with its state, models, last activity and controls.
 * @returns The page.
 */
export function DesksPage() {
  const desks = useDesks();
  const events = useLiveEvents();
  const [notice, setNotice] = useState<string | null>(null);

  const lastEventByDesk = useMemo(() => {
    const latest = new Map<string, AgentEvent>();
    for (const event of events) {
      if (event.desk !== null && !HIDDEN_KINDS.has(event.kind)) {
        latest.set(event.desk, event);
      }
    }
    return latest;
  }, [
    events,
  ]);

  /**
   * Pauses or resumes a desk.
   * @param desk The desk.
   */
  async function togglePause(desk: DeskSummary): Promise<void> {
    try {
      if (desk.paused) {
        await apiClient.resume(desk.name);
      } else {
        await apiClient.pause(desk.name);
      }
      desks.refresh();
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : String(failure));
    }
  }

  if (desks.document === null) {
    return <p className="muted">{desks.error ?? 'Loading the desks…'}</p>;
  }

  return (
    <div className="page">
      <div className="page-header">
        <h1>Desks</h1>
        <p className="muted">Each desk is its own agent with its own persona, models, schedule and memory.</p>
      </div>
      {notice !== null && (
        <div className="notice" role="status">
          <pre>{notice}</pre>
          <button type="button" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}
      <div className="desk-grid">
        {desks.document.desks.map((desk) => (
          <DeskCard
            key={desk.name}
            desk={desk}
            lastEvent={lastEventByDesk.get(desk.name) ?? null}
            onTogglePause={() => togglePause(desk)}
          />
        ))}
      </div>
    </div>
  );
}

/** What one desk card shows. */
interface DeskCardProperties {
  desk: DeskSummary;
  lastEvent: AgentEvent | null;
  onTogglePause: () => void;
}

/**
 * One desk's card.
 * @param properties The desk and its controls.
 * @returns The card.
 */
function DeskCard(properties: DeskCardProperties) {
  const navigate = useNavigate();
  const desk = properties.desk;
  const busy = desk.state !== 'idle';
  const lastEvent = properties.lastEvent;

  /** Opens the chat with this desk. */
  function openChat(): void {
    selectedDeskStore.choose(desk.name);
    navigate('/chat');
  }

  return (
    <article className={busy ? 'desk-card busy' : 'desk-card'}>
      <header className="desk-card-header">
        <h2>{desk.name}</h2>
        <span className={`state-badge state-${desk.state}`}>{desk.state}</span>
        {desk.paused && <span className="state-badge paused">paused</span>}
        {desk.queued > 0 && <span className="muted small">{desk.queued} waiting</span>}
      </header>
      <div className="desk-models">
        <span className="muted small">Models, in the order tried</span>
        {desk.models.length === 0 && <span className="small">No model: commands only</span>}
        {desk.models.map((line) => (
          <span key={line} className="mono">
            {line}
          </span>
        ))}
      </div>
      <div className="small muted">
        Session <span className="mono">{desk.session_id ?? '—'}</span>, {desk.exchanges} {desk.exchanges === 1 ? 'exchange' : 'exchanges'}
      </div>
      <div className="desk-last-event small">
        {lastEvent === null ? (
          <span className="muted">Nothing since this page opened.</span>
        ) : (
          <>
            <span className="mono muted">{formatter.time(lastEvent.created_at)}</span> {eventDescriber.describe(lastEvent).title}
          </>
        )}
      </div>
      <footer className="desk-card-buttons">
        <button className="primary" type="button" onClick={openChat}>
          Chat
        </button>
        <button type="button" onClick={properties.onTogglePause}>
          {desk.paused ? 'Resume' : 'Pause'}
        </button>
      </footer>
    </article>
  );
}
