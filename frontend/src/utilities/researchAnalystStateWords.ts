import type { ResearchAnalystSummary } from '../api/types';

const SHORT_WORDS: Record<string, string> = {
  idle: 'idle',
  busy: 'busy',
  sleeping: 'sleeping',
  waiting: 'waiting',
  stopped: 'stopped',
};

const EXPLANATIONS: Record<string, string> = {
  sleeping: 'sleeping — wakes on your next message',
  waiting: 'waiting for a turn slot',
};

const WORKING_STATES = new Set([
  'busy',
  'waiting',
]);

/** Puts a Research Analyst's state into words the same way on every page. */
export class ResearchAnalystStateWords {
  /**
   * A short name for a state, for badges and menus.
   * @param state The state the gateway reports, such as "sleeping".
   * @returns Such as "sleeping" or "waiting".
   */
  short(state: string): string {
    return SHORT_WORDS[state] ?? state;
  }

  /**
   * A state in a few plain words, saying what it means for the user where that is not obvious.
   * @param state The state the gateway reports.
   * @returns Such as "sleeping — wakes on your next message".
   */
  explained(state: string): string {
    return EXPLANATIONS[state] ?? this.short(state);
  }

  /**
   * An explanation for states that need one.
   * @param state The state the gateway reports.
   * @returns The explanation, or null for states whose name says enough.
   */
  explanation(state: string): string | null {
    return EXPLANATIONS[state] ?? null;
  }

  /**
   * Whether the Research Analyst has a turn running or waiting to start, so a new message steers it and Stop applies.
   * @param state The state the gateway reports.
   * @returns True while busy or waiting for a turn slot.
   */
  isWorking(state: string): boolean {
    return WORKING_STATES.has(state);
  }

  /**
   * A Research Analyst's whole state in words, with its pause.
   * @param research_analyst The Research Analyst.
   * @returns Such as "sleeping — wakes on your next message, paused".
   */
  describe(research_analyst: ResearchAnalystSummary): string {
    const words = this.explained(research_analyst.state);
    if (research_analyst.paused) {
      return `${words}, paused`;
    }
    return words;
  }
}

export const researchAnalystStateWords = new ResearchAnalystStateWords();
