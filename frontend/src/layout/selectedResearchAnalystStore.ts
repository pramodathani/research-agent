import { useSyncExternalStore } from 'react';

const STORAGE_KEY = 'research-agent.research_analyst';
const DEFAULT_RESEARCH_ANALYST = 'general';

type Listener = () => void;

/** Remembers which Research Analyst the research-analyst-specific pages show. */
export class SelectedResearchAnalystStore {
  private researchAnalystName: string;
  private readonly listeners = new Set<Listener>();

  /** Reads the Research Analyst chosen earlier. */
  constructor() {
    this.researchAnalystName = this.readSaved();
  }

  /**
   * The chosen Research Analyst.
   * @returns The Research Analyst's name.
   */
  current(): string {
    return this.researchAnalystName;
  }

  /**
   * Chooses a Research Analyst.
   * @param researchAnalystName The Research Analyst.
   */
  choose(researchAnalystName: string): void {
    if (researchAnalystName === this.researchAnalystName) {
      return;
    }
    this.researchAnalystName = researchAnalystName;
    try {
      window.localStorage.setItem(STORAGE_KEY, researchAnalystName);
    } catch {
      this.notify();
      return;
    }
    this.notify();
  }

  /**
   * Registers a listener for changes.
   * @param listener Called after every change.
   * @returns A function that removes the listener.
   */
  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  }

  /**
   * Reads the saved Research Analyst.
   * @returns The saved Research Analyst, or main.
   */
  private readSaved(): string {
    try {
      return window.localStorage.getItem(STORAGE_KEY) ?? DEFAULT_RESEARCH_ANALYST;
    } catch {
      return DEFAULT_RESEARCH_ANALYST;
    }
  }

  /** Calls every listener. */
  private notify(): void {
    for (const listener of this.listeners) {
      listener();
    }
  }
}

export const selectedResearchAnalystStore = new SelectedResearchAnalystStore();

/**
 * The chosen Research Analyst, kept up to date.
 * @returns The Research Analyst's name.
 */
export function useSelectedResearchAnalyst(): string {
  return useSyncExternalStore(
    (listener) => selectedResearchAnalystStore.subscribe(listener),
    () => selectedResearchAnalystStore.current(),
  );
}
