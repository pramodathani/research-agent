import { useEffect, useMemo, useState } from 'react';

import { apiClient } from '../api/apiClient';
import type { AgentEvent } from '../api/types';
import { EventRow } from '../components/EventRow';
import { useLiveEvents } from '../hooks/useLiveEvents';
import { useResearchAnalysts } from '../layout/researchAnalystsContext';
import { eventDescriber } from '../utilities/eventDescriber';
import { eventMerger } from '../utilities/eventMerger';

const JOURNAL_LIMIT = 1000;
const MOST_ROWS_SHOWN = 600;
const ALL_RESEARCH_ANALYSTS = '';

/**
 * A live feed of every Research Analyst's events today, newest first, with filters.
 * @returns The page.
 */
export function ActivityPage() {
  const research_analysts = useResearchAnalysts();
  const liveEvents = useLiveEvents();
  const [loaded, setLoaded] = useState<AgentEvent[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [researchAnalystFilter, setResearchAnalystFilter] = useState(ALL_RESEARCH_ANALYSTS);
  const [showQuiet, setShowQuiet] = useState(false);
  const [search, setSearch] = useState('');
  const researchAnalystNames = useMemo(() => (research_analysts.document?.research_analysts ?? []).map((research_analyst) => research_analyst.name), [
    research_analysts.document,
  ]);
  const researchAnalystNamesKey = researchAnalystNames.join(',');

  useEffect(() => {
    if (!researchAnalystNamesKey) {
      return;
    }
    let cancelled = false;
    apiClient
      .allJournals(researchAnalystNamesKey.split(','), JOURNAL_LIMIT)
      .then((document) => {
        if (!cancelled) {
          setLoaded(document.events);
        }
      })
      .catch((failure: unknown) => {
        if (!cancelled) {
          setLoadError(failure instanceof Error ? failure.message : String(failure));
        }
      });
    return () => {
      cancelled = true;
    };
  }, [
    researchAnalystNamesKey,
  ]);

  const rows = useMemo(() => {
    const needle = search.trim().toLowerCase();
    const kept = [];
    const merged = eventMerger.merge(loaded, liveEvents);
    for (let index = merged.length - 1; index >= 0 && kept.length < MOST_ROWS_SHOWN; index -= 1) {
      const event = merged[index];
      if (event.kind === 'text_delta') {
        continue;
      }
      if (researchAnalystFilter !== ALL_RESEARCH_ANALYSTS && event.research_analyst !== researchAnalystFilter && event.research_analyst !== null) {
        continue;
      }
      const description = eventDescriber.describe(event);
      if (!showQuiet && description.tone === 'quiet') {
        continue;
      }
      if (needle && !`${description.title} ${description.detail}`.toLowerCase().includes(needle)) {
        continue;
      }
      kept.push(event);
    }
    return kept;
  }, [
    loaded,
    liveEvents,
    researchAnalystFilter,
    showQuiet,
    search,
  ]);

  return (
    <div className="page">
      <div className="page-header">
        <h1>Activity</h1>
        <p className="muted">Everything the Research Analysts did today, newest first. New events appear as they happen.</p>
      </div>
      <div className="filters">
        <select value={researchAnalystFilter} onChange={(change) => setResearchAnalystFilter(change.target.value)} aria-label="Research Analyst">
          <option value={ALL_RESEARCH_ANALYSTS}>All Research Analysts</option>
          {researchAnalystNames.map((name) => (
            <option key={name} value={name}>
              {name}
            </option>
          ))}
        </select>
        <input value={search} onChange={(change) => setSearch(change.target.value)} placeholder="Search" aria-label="Search" />
        <label className="checkbox">
          <input type="checkbox" checked={showQuiet} onChange={(change) => setShowQuiet(change.target.checked)} />
          Show routine events (token use, turn start and end, account checks)
        </label>
      </div>
      {loadError !== null && <p className="error-text">Could not read the journals: {loadError}</p>}
      <div className="panel feed">
        {rows.length === 0 && <p className="muted">Nothing matches.</p>}
        {rows.map((event) => (
          <EventRow key={eventMerger.key(event)} event={event} showResearchAnalyst={researchAnalystFilter === ALL_RESEARCH_ANALYSTS} />
        ))}
      </div>
    </div>
  );
}
