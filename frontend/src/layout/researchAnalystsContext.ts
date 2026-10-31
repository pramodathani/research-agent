import { createContext, useContext } from 'react';

import type { ResearchAnalystsDocument } from '../api/types';

/** The Research Analysts' latest state, shared by the layout with every page. */
export interface ResearchAnalystsContextValue {
  document: ResearchAnalystsDocument | null;
  error: string | null;
  refresh: () => Promise<void>;
}

export const ResearchAnalystsContext = createContext<ResearchAnalystsContextValue>({
  document: null,
  error: null,
  refresh: () => Promise.resolve(),
});

/**
 * The Research Analysts' latest state.
 * @returns The Research Analysts document, its error and a refresh function.
 */
export function useResearchAnalysts(): ResearchAnalystsContextValue {
  return useContext(ResearchAnalystsContext);
}
