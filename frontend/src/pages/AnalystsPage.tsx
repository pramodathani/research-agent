import { type FormEvent, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router';

import { apiClient } from '../api/apiClient';
import type { AgentEvent, AnalystRecord, AnalystSummary } from '../api/types';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { useLiveEvents } from '../hooks/useLiveEvents';
import { usePolled } from '../hooks/usePolled';
import { useAnalysts } from '../layout/analystsContext';
import { selectedAnalystStore } from '../layout/selectedAnalystStore';
import { analystStateWords } from '../utilities/analystStateWords';
import { eventDescriber } from '../utilities/eventDescriber';
import { formatter } from '../utilities/formatter';

const RECORDS_REFRESH_MILLISECONDS = 30000;
const ANALYST_NAME_PATTERN = /^[a-z][a-z0-9_-]{0,39}$/;
const ANALYST_NAME_RULE = 'A name uses lower-case letters, digits, hyphens and underscores, starts with a letter, and is at most 40 characters long, such as momentum or pead-2.';
const HIDDEN_KINDS = new Set([
  'model_usage',
  'rate_limit',
  'turn_finished',
  'analyst_sleeping',
]);
const ROSTER_KINDS = new Set([
  'analyst_created',
  'analyst_retired',
]);

/**
 * The home page: one card per analyst with its project, state, models, last activity and controls, a form for a new analyst, and the retired analysts.
 * @returns The page.
 */
export function AnalystsPage() {
  const analysts = useAnalysts();
  const records = usePolled(() => apiClient.analystRecords(), RECORDS_REFRESH_MILLISECONDS);
  const events = useLiveEvents();
  const navigate = useNavigate();
  const [notice, setNotice] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [retiring, setRetiring] = useState<string | null>(null);
  const [restoring, setRestoring] = useState<string | null>(null);
  const lastEvent = events.length > 0 ? events[events.length - 1] : null;
  const refreshRecords = records.refresh;

  useEffect(() => {
    if (lastEvent !== null && ROSTER_KINDS.has(lastEvent.kind)) {
      void refreshRecords();
    }
  }, [
    lastEvent,
    refreshRecords,
  ]);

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

  const recordByName = useMemo(() => {
    const byName = new Map<string, AnalystRecord>();
    for (const record of records.data?.records ?? []) {
      byName.set(record.name, record);
    }
    return byName;
  }, [
    records.data,
  ]);

  const retiredRecords = useMemo(() => {
    const retired = [];
    for (const record of records.data?.records ?? []) {
      if (record.retired) {
        retired.push(record);
      }
    }
    return retired;
  }, [
    records.data,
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
      void analysts.refresh();
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : String(failure));
    }
  }

  /**
   * Retires an analyst, then reads the lists again.
   * @param analystName The analyst.
   */
  async function retire(analystName: string): Promise<void> {
    await apiClient.retireAnalyst(analystName);
    await Promise.all([
      analysts.refresh(),
      refreshRecords(),
    ]);
  }

  /**
   * Brings a retired analyst back, then reads the lists again.
   * @param analystName The analyst.
   */
  async function restore(analystName: string): Promise<void> {
    setRestoring(analystName);
    try {
      await apiClient.restoreAnalyst(analystName);
      await Promise.all([
        analysts.refresh(),
        refreshRecords(),
      ]);
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : String(failure));
    } finally {
      setRestoring(null);
    }
  }

  /**
   * Shows a new analyst's chat once the lists know about it, so its introduction can be watched as it arrives.
   * @param analystName The new analyst.
   */
  async function openNewAnalyst(analystName: string): Promise<void> {
    await Promise.all([
      analysts.refresh(),
      refreshRecords(),
    ]);
    setFormOpen(false);
    selectedAnalystStore.choose(analystName);
    void navigate('/chat');
  }

  if (analysts.document === null) {
    return <p className="muted">{analysts.error ?? 'Loading the analysts…'}</p>;
  }

  const runningAnalysts = analysts.document.analysts;
  const canRetire = runningAnalysts.length > 1;

  return (
    <div className="page">
      <div className="page-header analysts-header">
        <div className="analysts-heading">
          <h1>Analysts</h1>
          <p className="muted">Each analyst is its own agent with its own project, persona, models, schedule and memory.</p>
        </div>
        {!formOpen && (
          <button className="primary new-analyst-button" type="button" onClick={() => setFormOpen(true)}>
            New analyst
          </button>
        )}
      </div>
      {notice !== null && (
        <div className="notice" role="status">
          <pre>{notice}</pre>
          <button type="button" onClick={() => setNotice(null)}>
            Dismiss
          </button>
        </div>
      )}
      {formOpen && <NewAnalystForm onCreated={openNewAnalyst} onCancel={() => setFormOpen(false)} />}
      <div className="analyst-grid">
        {runningAnalysts.map((analyst) => (
          <AnalystCard
            key={analyst.name}
            analyst={analyst}
            record={recordByName.get(analyst.name) ?? null}
            lastEvent={lastEventByAnalyst.get(analyst.name) ?? null}
            canRetire={canRetire}
            onTogglePause={() => togglePause(analyst)}
            onRetire={() => setRetiring(analyst.name)}
          />
        ))}
      </div>
      {retiredRecords.length > 0 && (
        <section className="panel retired-analysts">
          <h2>Retired analysts</h2>
          <p className="muted small">A retired analyst does not run, but its files, memory and study are kept. Restoring it brings it back with its sessions.</p>
          <ul className="retired-list">
            {retiredRecords.map((record) => (
              <li key={record.name} className="retired-item">
                <div className="retired-text">
                  <strong>{record.name}</strong>
                  {record.created_at && <span className="muted small"> created {formatter.dayTime(record.created_at)}</span>}
                  {record.project && <p className="analyst-project small">{record.project}</p>}
                </div>
                <button type="button" onClick={() => restore(record.name)} disabled={restoring !== null}>
                  {restoring === record.name ? 'Restoring…' : 'Restore'}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {records.error !== null && <p className="error-text small">Could not read the analysts&apos; records: {records.error}</p>}
      {retiring !== null && (
        <ConfirmDialog
          title={`Retire ${retiring}?`}
          explanation={`${retiring} stops: it no longer answers messages, runs its schedule or receives heartbeats. Its files, memory and study stay in its folder, and you can restore it at any time from Retired analysts on this page.`}
          confirmLabel="Retire"
          askReason={false}
          onConfirm={async () => retire(retiring)}
          onClose={() => setRetiring(null)}
        />
      )}
    </div>
  );
}

/** What one analyst card shows. */
interface AnalystCardProperties {
  analyst: AnalystSummary;
  record: AnalystRecord | null;
  lastEvent: AgentEvent | null;
  canRetire: boolean;
  onTogglePause: () => void;
  onRetire: () => void;
}

/**
 * One analyst's card.
 * @param properties The analyst, its record and its controls.
 * @returns The card.
 */
function AnalystCard(properties: AnalystCardProperties) {
  const navigate = useNavigate();
  const analyst = properties.analyst;
  const record = properties.record;
  const working = analystStateWords.isWorking(analyst.state);
  const stateExplanation = analystStateWords.explanation(analyst.state);
  const lastEvent = properties.lastEvent;

  /** Opens the chat with this analyst. */
  function openChat(): void {
    selectedAnalystStore.choose(analyst.name);
    void navigate('/chat');
  }

  return (
    <article className={working ? 'analyst-card busy' : 'analyst-card'}>
      <header className="analyst-card-header">
        <h2>{analyst.name}</h2>
        <span className={`state-badge state-${analyst.state}`} title={analystStateWords.explained(analyst.state)}>
          {analystStateWords.short(analyst.state)}
        </span>
        {analyst.paused && <span className="state-badge paused">paused</span>}
        {analyst.queued > 0 && <span className="muted small">{analyst.queued} waiting</span>}
      </header>
      {stateExplanation !== null && <div className="small muted">{stateExplanation}</div>}
      {record !== null && record.project && (
        <div className="analyst-project-block">
          <span className="muted small">Project</span>
          <p className="analyst-project" title={record.project}>
            {record.project}
          </p>
          {record.source && <SourceLine source={record.source} />}
        </div>
      )}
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
        {properties.canRetire && (
          <>
            <span className="spacer" />
            <button className="danger" type="button" onClick={properties.onRetire}>
              Retire
            </button>
          </>
        )}
      </footer>
    </article>
  );
}

/**
 * The paper, link or title an analyst's project starts from, as a link when it is a web address.
 * @param properties The source text.
 * @returns The line.
 */
function SourceLine(properties: { source: string }) {
  const source = properties.source;
  const isAddress = source.startsWith('https://') || source.startsWith('http://');
  return (
    <div className="analyst-source small">
      <span className="muted">Source </span>
      {isAddress ? (
        <a href={source} target="_blank" rel="noreferrer">
          {source}
        </a>
      ) : (
        <span>{source}</span>
      )}
    </div>
  );
}

/** What the new analyst form needs. */
interface NewAnalystFormProperties {
  onCreated: (analystName: string) => Promise<void>;
  onCancel: () => void;
}

/**
 * A form that creates an analyst; the gateway starts it at once and asks it to introduce itself.
 * @param properties What to do after creating or on cancel.
 * @returns The form.
 */
function NewAnalystForm(properties: NewAnalystFormProperties) {
  const [name, setName] = useState('');
  const [project, setProject] = useState('');
  const [source, setSource] = useState('');
  const [instructions, setInstructions] = useState('');
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const trimmedName = name.trim();
  const nameProblem = trimmedName && !ANALYST_NAME_PATTERN.test(trimmedName) ? ANALYST_NAME_RULE : null;
  const ready = Boolean(trimmedName) && nameProblem === null && Boolean(project.trim()) && !working;

  /**
   * Creates the analyst and hands its name on.
   * @param event The form's submit event.
   */
  async function create(event: FormEvent): Promise<void> {
    event.preventDefault();
    if (!ready) {
      return;
    }
    setWorking(true);
    setError(null);
    try {
      await apiClient.createAnalyst({
        name: trimmedName,
        project: project.trim(),
        source: source.trim(),
        instructions: instructions.trim(),
        introduce: true,
      });
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : String(failure));
      setWorking(false);
      return;
    }
    await properties.onCreated(trimmedName);
  }

  return (
    <form className="panel job-form new-analyst-form" onSubmit={create}>
      <h2>New analyst</h2>
      <p className="muted small">The analyst starts at once, restates its project, proposes its first steps and waits for your go-ahead in its chat.</p>
      <div className="form-grid">
        <label className="field">
          <span>Name</span>
          <input
            className="mono"
            value={name}
            onChange={(change) => setName(change.target.value)}
            placeholder="momentum"
            autoCapitalize="none"
            autoCorrect="off"
            spellCheck={false}
            maxLength={40}
            autoFocus
          />
          {nameProblem !== null && <span className="error-text">{nameProblem}</span>}
        </label>
        <label className="field">
          <span>Source: a paper, link or title (optional)</span>
          <input value={source} onChange={(change) => setSource(change.target.value)} placeholder="Jegadeesh and Titman (1993)" />
        </label>
      </div>
      <label className="field">
        <span>Project: what the analyst should study</span>
        <textarea rows={4} value={project} onChange={(change) => setProject(change.target.value)} placeholder="Test whether 12-month momentum earns excess returns on NSE shares after costs." />
      </label>
      <label className="field">
        <span>Instructions: anything else it should know or do (optional)</span>
        <textarea rows={3} value={instructions} onChange={(change) => setInstructions(change.target.value)} />
      </label>
      {error !== null && <p className="error-text">{error}</p>}
      <div className="dialog-buttons">
        <button type="button" onClick={properties.onCancel} disabled={working}>
          Cancel
        </button>
        <button className="primary" type="submit" disabled={!ready}>
          {working ? 'Creating…' : 'Create analyst'}
        </button>
      </div>
    </form>
  );
}
