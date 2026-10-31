import { type KeyboardEvent, useEffect, useRef, useState } from 'react';

import type { ResearchAnalystSummary } from '../api/types';
import { researchAnalystStateWords } from '../utilities/researchAnalystStateWords';
import { selectedResearchAnalystStore } from './selectedResearchAnalystStore';

/** What the Research Analyst menu shows. */
interface ResearchAnalystMenuProperties {
  research_analysts: ResearchAnalystSummary[];
  selectedResearchAnalyst: string;
}

/**
 * The header's Research Analyst chooser: a button with the chosen Research Analyst's name that opens a list of every Research Analyst, styled like Claude Code's menus.
 * @param properties The Research Analysts and the chosen one.
 * @returns The menu.
 */
export function ResearchAnalystMenu(properties: ResearchAnalystMenuProperties) {
  const [open, setOpen] = useState(false);
  const [highlighted, setHighlighted] = useState(0);
  const menuReference = useRef<HTMLDivElement>(null);
  const buttonReference = useRef<HTMLButtonElement>(null);
  const research_analysts = properties.research_analysts;

  useEffect(() => {
    if (!open) {
      return;
    }

    /**
     * Closes the menu when the user clicks anywhere outside it.
     * @param event The mouse event.
     */
    function closeOnOutsideClick(event: MouseEvent): void {
      if (menuReference.current !== null && !menuReference.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }

    document.addEventListener('mousedown', closeOnOutsideClick);
    return () => {
      document.removeEventListener('mousedown', closeOnOutsideClick);
    };
  }, [
    open,
  ]);

  /** Opens the menu with the chosen Research Analyst highlighted. */
  function openMenu(): void {
    const index = research_analysts.findIndex((research_analyst) => research_analyst.name === properties.selectedResearchAnalyst);
    setHighlighted(Math.max(index, 0));
    setOpen(true);
  }

  /**
   * Chooses a Research Analyst and closes the menu.
   * @param researchAnalystName The Research Analyst.
   */
  function choose(researchAnalystName: string): void {
    selectedResearchAnalystStore.choose(researchAnalystName);
    setOpen(false);
    buttonReference.current?.focus();
  }

  /**
   * Moves through the list with the arrow keys, chooses with Enter, and closes with Escape.
   * @param event The key event.
   */
  function handleKey(event: KeyboardEvent<HTMLDivElement>): void {
    if (!open) {
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        event.preventDefault();
        openMenu();
      }
      return;
    }
    if (event.key === 'Escape') {
      event.preventDefault();
      setOpen(false);
      buttonReference.current?.focus();
    } else if (event.key === 'ArrowDown') {
      event.preventDefault();
      setHighlighted((index) => (index + 1) % research_analysts.length);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setHighlighted((index) => (index - 1 + research_analysts.length) % research_analysts.length);
    } else if (event.key === 'Enter' && research_analysts[highlighted] !== undefined) {
      event.preventDefault();
      choose(research_analysts[highlighted].name);
    }
  }

  return (
    <div className="research-analyst-menu" ref={menuReference} onKeyDown={handleKey}>
      <button
        ref={buttonReference}
        type="button"
        className={open ? 'research-analyst-menu-button open' : 'research-analyst-menu-button'}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => (open ? setOpen(false) : openMenu())}
      >
        {properties.selectedResearchAnalyst}
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      {open && (
        <ul className="research-analyst-menu-list" role="listbox" aria-label="Research Analyst">
          {research_analysts.map((research_analyst, index) => {
            const chosen = research_analyst.name === properties.selectedResearchAnalyst;
            let className = 'research-analyst-menu-item';
            let dotClassName = 'research-analyst-menu-dot';
            if (researchAnalystStateWords.isWorking(research_analyst.state)) {
              dotClassName = `${dotClassName} busy`;
            } else if (research_analyst.state === 'sleeping') {
              dotClassName = `${dotClassName} sleeping`;
            }
            if (index === highlighted) {
              className = `${className} highlighted`;
            }
            return (
              <li
                key={research_analyst.name}
                role="option"
                aria-selected={chosen}
                className={className}
                onMouseEnter={() => setHighlighted(index)}
                onClick={() => choose(research_analyst.name)}
              >
                <span className={dotClassName} />
                <span className="research-analyst-menu-name">{research_analyst.name}</span>
                <span className="research-analyst-menu-state" title={researchAnalystStateWords.describe(research_analyst)}>
                  {research_analyst.paused ? 'paused' : researchAnalystStateWords.short(research_analyst.state)}
                </span>
                <svg className={chosen ? 'research-analyst-menu-check' : 'research-analyst-menu-check hidden'} viewBox="0 0 16 16" aria-hidden="true">
                  <path d="M3.5 8.5l3 3 6-7" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
