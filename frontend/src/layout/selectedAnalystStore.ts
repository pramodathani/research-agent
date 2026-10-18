import { useSyncExternalStore } from 'react';

const STORAGE_KEY = 'research-agent.analyst';
const DEFAULT_ANALYST = 'general';

type Listener = () => void;

/** Remembers which analyst the analyst-specific pages show. */
export class SelectedAnalystStore {
  private analystName: string;
  private readonly listeners = new Set<Listener>();

  /** Reads the analyst chosen earlier. */
  constructor() {
    this.analystName = this.readSaved();
  }

  /**
   * The chosen analyst.
   * @returns The analyst's name.
   */
  current(): string {
    return this.analystName;
  }

  /**
   * Chooses an analyst.
   * @param analystName The analyst.
   */
  choose(analystName: string): void {
    if (analystName === this.analystName) {
      return;
    }
    this.analystName = analystName;
    try {
      window.localStorage.setItem(STORAGE_KEY, analystName);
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
   * Reads the saved analyst.
   * @returns The saved analyst, or main.
   */
  private readSaved(): string {
    try {
      return window.localStorage.getItem(STORAGE_KEY) ?? DEFAULT_ANALYST;
    } catch {
      return DEFAULT_ANALYST;
    }
  }

  /** Calls every listener. */
  private notify(): void {
    for (const listener of this.listeners) {
      listener();
    }
  }
}

export const selectedAnalystStore = new SelectedAnalystStore();

/**
 * The chosen analyst, kept up to date.
 * @returns The analyst's name.
 */
export function useSelectedAnalyst(): string {
  return useSyncExternalStore(
    (listener) => selectedAnalystStore.subscribe(listener),
    () => selectedAnalystStore.current(),
  );
}
