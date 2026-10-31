import { type FormEvent, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router';

import { apiClient } from '../api/apiClient';
import type { AgentEvent, ResearchAnalystRecord, ResearchAnalystSummary } from '../api/types';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { useLiveEvents } from '../hooks/useLiveEvents';
import { usePolled } from '../hooks/usePolled';
import { useResearchAnalysts } from '../layout/researchAnalystsContext';
import { selectedResearchAnalystStore } from '../layout/selectedResearchAnalystStore';
import { researchAnalystStateWords } from '../utilities/researchAnalystStateWords';
import { eventDescriber } from '../utilities/eventDescriber';
import { formatter } from '../utilities/formatter';

const RECORDS_REFRESH_MILLISECONDS = 30000;
const RESEARCH_ANALYST_NAME_PATTERN = /^[a-z][a-z0-9_-]{0,199}$/;
const RESEARCH_ANALYST_NAME_RULE = 'A name uses lower-case letters, digits, hyphens and underscores, starts with a letter, and is at most 200 characters long, such as momentum or pead-2.';
const HIDDEN_KINDS = new Set([
  'model_usage',
  'rate_limit',
  'turn_finished',
  'research_analyst_sleeping',
]);
const ROSTER_KINDS = new Set([
  'research_analyst_created',
  'research_analyst_retired',
]);

/**
 * The home page: one card per Research Analyst with its project, state, models, last activity and controls, a form for a new Research Analyst, and the retired Research Analysts.
 * @returns The page.
 */
export function ResearchAnalystsPage() {
  const research_analysts = useResearchAnalysts();
  const records = usePolled(() => apiClient.researchAnalystRecords(), RECORDS_REFRESH_MILLISECONDS);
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

  const lastEventByResearchAnalyst = useMemo(() => {
    const latest = new Map<string, AgentEvent>();
    for (const event of events) {
      if (event.research_analyst !== null && !HIDDEN_KINDS.has(event.kind)) {
        latest.set(event.research_analyst, event);
      }
    }
    return latest;
  }, [
    events,
  ]);

  const recordByName = useMemo(() => {
    const byName = new Map<string, ResearchAnalystRecord>();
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
   * Pauses or resumes a Research Analyst.
   * @param research_analyst The Research Analyst.
   */
  async function togglePause(research_analyst: ResearchAnalystSummary): Promise<void> {
    try {
      if (research_analyst.paused) {
        await apiClient.resume(research_analyst.name);
      } else {
        await apiClient.pause(research_analyst.name);
      }
      void research_analysts.refresh();
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : String(failure));
    }
  }

  /**
   * Retires a Research Analyst, then reads the lists again.
   * @param researchAnalystName The Research Analyst.
   */
  async function retire(researchAnalystName: string): Promise<void> {
    await apiClient.retireResearchAnalyst(researchAnalystName);
    await Promise.all([
      research_analysts.refresh(),
      refreshRecords(),
    ]);
  }

  /**
   * Brings a retired Research Analyst back, then reads the lists again.
   * @param researchAnalystName The Research Analyst.
   */
  async function restore(researchAnalystName: string): Promise<void> {
    setRestoring(researchAnalystName);
    try {
      await apiClient.restoreResearchAnalyst(researchAnalystName);
      await Promise.all([
        research_analysts.refresh(),
        refreshRecords(),
      ]);
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : String(failure));
    } finally {
      setRestoring(null);
    }
  }

  /**
   * Shows a new Research Analyst's chat once the lists know about it, so its introduction can be watched as it arrives.
   * @param researchAnalystName The new Research Analyst.
   */
  async function openNewResearchAnalyst(researchAnalystName: string): Promise<void> {
    await Promise.all([
      research_analysts.refresh(),
      refreshRecords(),
    ]);
    setFormOpen(false);
    selectedResearchAnalystStore.choose(researchAnalystName);
    void navigate('/chat');
  }

  if (research_analysts.document === null) {
    return <p className="muted">{research_analysts.error ?? 'Loading the Research Analysts…'}</p>;
  }

  const runningResearchAnalysts = research_analysts.document.research_analysts;
  const canRetire = runningResearchAnalysts.length > 1;

  return (
    <div className="page">
      <div className="page-header research-analysts-header">
        <div className="research-analysts-heading">
          <h1>Research Analysts</h1>
          <p className="muted">Each Research Analyst is its own agent with its own project, persona, models, schedule and memory.</p>
        </div>
        {!formOpen && (
          <button className="primary new-research-analyst-button" type="button" onClick={() => setFormOpen(true)}>
            New Research Analyst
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
      {formOpen && <NewResearchAnalystForm onCreated={openNewResearchAnalyst} onCancel={() => setFormOpen(false)} />}
      <div className="research-analyst-grid">
        {runningResearchAnalysts.map((research_analyst) => (
          <ResearchAnalystCard
            key={research_analyst.name}
            research_analyst={research_analyst}
            record={recordByName.get(research_analyst.name) ?? null}
            lastEvent={lastEventByResearchAnalyst.get(research_analyst.name) ?? null}
            canRetire={canRetire}
            onTogglePause={() => togglePause(research_analyst)}
            onRetire={() => setRetiring(research_analyst.name)}
          />
        ))}
      </div>
      {retiredRecords.length > 0 && (
        <section className="panel retired-research-analysts">
          <h2>Retired Research Analysts</h2>
          <p className="muted small">A retired Research Analyst does not run, but its files, memory and study are kept. Restoring it brings it back with its sessions.</p>
          <ul className="retired-list">
            {retiredRecords.map((record) => (
              <li key={record.name} className="retired-item">
                <div className="retired-text">
                  <strong>{record.name}</strong>
                  {record.created_at && <span className="muted small"> created {formatter.dayTime(record.created_at)}</span>}
                  {record.project && <p className="research-analyst-project small">{record.project}</p>}
                </div>
                <button type="button" onClick={() => restore(record.name)} disabled={restoring !== null}>
                  {restoring === record.name ? 'Restoring…' : 'Restore'}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
      {records.error !== null && <p className="error-text small">Could not read the research_analysts&apos; records: {records.error}</p>}
      {retiring !== null && (
        <ConfirmDialog
          title={`Retire ${retiring}?`}
          explanation={`${retiring} stops: it no longer answers messages, runs its schedule or receives heartbeats. Its files, memory and study stay in its folder, and you can restore it at any time from Retired Research Analysts on this page.`}
          confirmLabel="Retire"
          askReason={false}
          onConfirm={async () => retire(retiring)}
          onClose={() => setRetiring(null)}
        />
      )}
    </div>
  );
}

/** What one Research Analyst card shows. */
interface ResearchAnalystCardProperties {
  research_analyst: ResearchAnalystSummary;
  record: ResearchAnalystRecord | null;
  lastEvent: AgentEvent | null;
  canRetire: boolean;
  onTogglePause: () => void;
  onRetire: () => void;
}

/**
 * One Research Analyst's card.
 * @param properties The Research Analyst, its record and its controls.
 * @returns The card.
 */
function ResearchAnalystCard(properties: ResearchAnalystCardProperties) {
  const navigate = useNavigate();
  const research_analyst = properties.research_analyst;
  const record = properties.record;
  const working = researchAnalystStateWords.isWorking(research_analyst.state);
  const stateExplanation = researchAnalystStateWords.explanation(research_analyst.state);
  const lastEvent = properties.lastEvent;

  /** Opens the chat with this Research Analyst. */
  function openChat(): void {
    selectedResearchAnalystStore.choose(research_analyst.name);
    void navigate('/chat');
  }

  return (
    <article className={working ? 'research-analyst-card busy' : 'research-analyst-card'}>
      <header className="research-analyst-card-header">
        <h2>{research_analyst.name}</h2>
        <span className={`state-badge state-${research_analyst.state}`} title={researchAnalystStateWords.explained(research_analyst.state)}>
          {researchAnalystStateWords.short(research_analyst.state)}
        </span>
        {research_analyst.paused && <span className="state-badge paused">paused</span>}
        {research_analyst.queued > 0 && <span className="muted small">{research_analyst.queued} waiting</span>}
      </header>
      {stateExplanation !== null && <div className="small muted">{stateExplanation}</div>}
      {record !== null && record.project && (
        <div className="research-analyst-project-block">
          <span className="muted small">Project</span>
          <p className="research-analyst-project" title={record.project}>
            {record.project}
          </p>
          {record.source && <SourceLine source={record.source} />}
        </div>
      )}
      <div className="research-analyst-models">
        <span className="muted small">Models, in the order tried</span>
        {research_analyst.models.length === 0 && <span className="small">No model: commands only</span>}
        {research_analyst.models.map((line) => (
          <span key={line} className="mono">
            {line}
          </span>
        ))}
      </div>
      <div className="small muted">
        Session <span className="mono">{research_analyst.session_id ?? '—'}</span>, {research_analyst.exchanges} {research_analyst.exchanges === 1 ? 'exchange' : 'exchanges'}
      </div>
      <div className="research-analyst-last-event small">
        {lastEvent === null ? (
          <span className="muted">Nothing since this page opened.</span>
        ) : (
          <>
            <span className="mono muted">{formatter.time(lastEvent.created_at)}</span> {eventDescriber.describe(lastEvent).title}
          </>
        )}
      </div>
      <footer className="research-analyst-card-buttons">
        <button className="primary" type="button" onClick={openChat}>
          Chat
        </button>
        <button type="button" onClick={properties.onTogglePause}>
          {research_analyst.paused ? 'Resume' : 'Pause'}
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
 * The paper, link or title a Research Analyst's project starts from, as a link when it is a web address.
 * @param properties The source text.
 * @returns The line.
 */
function SourceLine(properties: { source: string }) {
  const source = properties.source;
  const isAddress = source.startsWith('https://') || source.startsWith('http://');
  return (
    <div className="research-analyst-source small">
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

/** What the new Research Analyst form needs. */
interface NewResearchAnalystFormProperties {
  onCreated: (researchAnalystName: string) => Promise<void>;
  onCancel: () => void;
}

/**
 * A form that creates a Research Analyst; the gateway starts it at once and asks it to introduce itself.
 * @param properties What to do after creating or on cancel.
 * @returns The form.
 */
function NewResearchAnalystForm(properties: NewResearchAnalystFormProperties) {
  const [name, setName] = useState('');
  const [project, setProject] = useState('');
  const [source, setSource] = useState('');
  const [instructions, setInstructions] = useState('');
  const [working, setWorking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const trimmedName = name.trim();
  const nameProblem = trimmedName && !RESEARCH_ANALYST_NAME_PATTERN.test(trimmedName) ? RESEARCH_ANALYST_NAME_RULE : null;
  const ready = Boolean(trimmedName) && nameProblem === null && Boolean(project.trim()) && !working;

  /**
   * Creates the Research Analyst and hands its name on.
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
      await apiClient.createResearchAnalyst({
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
    <form className="panel job-form new-research-analyst-form" onSubmit={create}>
      <h2>New Research Analyst</h2>
      <p className="muted small">The Research Analyst starts at once, restates its project, proposes its first steps and waits for your go-ahead in its chat.</p>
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
            maxLength={200}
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
        <span>Project: what the Research Analyst should study</span>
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
          {working ? 'Creating…' : 'Create Research Analyst'}
        </button>
      </div>
    </form>
  );
}
