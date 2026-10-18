import { createContext, useContext } from 'react';

import type { AnalystsDocument } from '../api/types';

/** The analysts' latest state, shared by the layout with every page. */
export interface AnalystsContextValue {
  document: AnalystsDocument | null;
  error: string | null;
  refresh: () => Promise<void>;
}

export const AnalystsContext = createContext<AnalystsContextValue>({
  document: null,
  error: null,
  refresh: () => Promise.resolve(),
});

/**
 * The analysts' latest state.
 * @returns The analysts document, its error and a refresh function.
 */
export function useAnalysts(): AnalystsContextValue {
  return useContext(AnalystsContext);
}
