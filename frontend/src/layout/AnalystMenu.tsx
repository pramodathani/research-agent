import { type KeyboardEvent, useEffect, useRef, useState } from 'react';

import type { AnalystSummary } from '../api/types';
import { analystStateWords } from '../utilities/analystStateWords';
import { selectedAnalystStore } from './selectedAnalystStore';

/** What the analyst menu shows. */
interface AnalystMenuProperties {
  analysts: AnalystSummary[];
  selectedAnalyst: string;
}

/**
 * The header's analyst chooser: a button with the chosen analyst's name that opens a list of every analyst, styled like Claude Code's menus.
 * @param properties The analysts and the chosen one.
 * @returns The menu.
 */
export function AnalystMenu(properties: AnalystMenuProperties) {
  const [open, setOpen] = useState(false);
  const [highlighted, setHighlighted] = useState(0);
  const menuReference = useRef<HTMLDivElement>(null);
  const buttonReference = useRef<HTMLButtonElement>(null);
  const analysts = properties.analysts;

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

  /** Opens the menu with the chosen analyst highlighted. */
  function openMenu(): void {
    const index = analysts.findIndex((analyst) => analyst.name === properties.selectedAnalyst);
    setHighlighted(Math.max(index, 0));
    setOpen(true);
  }

  /**
   * Chooses an analyst and closes the menu.
   * @param analystName The analyst.
   */
  function choose(analystName: string): void {
    selectedAnalystStore.choose(analystName);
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
      setHighlighted((index) => (index + 1) % analysts.length);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setHighlighted((index) => (index - 1 + analysts.length) % analysts.length);
    } else if (event.key === 'Enter' && analysts[highlighted] !== undefined) {
      event.preventDefault();
      choose(analysts[highlighted].name);
    }
  }

  return (
    <div className="analyst-menu" ref={menuReference} onKeyDown={handleKey}>
      <button
        ref={buttonReference}
        type="button"
        className={open ? 'analyst-menu-button open' : 'analyst-menu-button'}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => (open ? setOpen(false) : openMenu())}
      >
        {properties.selectedAnalyst}
        <svg viewBox="0 0 16 16" aria-hidden="true">
          <path d="M4 6l4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      {open && (
        <ul className="analyst-menu-list" role="listbox" aria-label="Analyst">
          {analysts.map((analyst, index) => {
            const chosen = analyst.name === properties.selectedAnalyst;
            let className = 'analyst-menu-item';
            let dotClassName = 'analyst-menu-dot';
            if (analystStateWords.isWorking(analyst.state)) {
              dotClassName = `${dotClassName} busy`;
            } else if (analyst.state === 'sleeping') {
              dotClassName = `${dotClassName} sleeping`;
            }
            if (index === highlighted) {
              className = `${className} highlighted`;
            }
            return (
              <li
                key={analyst.name}
                role="option"
                aria-selected={chosen}
                className={className}
                onMouseEnter={() => setHighlighted(index)}
                onClick={() => choose(analyst.name)}
              >
                <span className={dotClassName} />
                <span className="analyst-menu-name">{analyst.name}</span>
                <span className="analyst-menu-state" title={analystStateWords.describe(analyst)}>
                  {analyst.paused ? 'paused' : analystStateWords.short(analyst.state)}
                </span>
                <svg className={chosen ? 'analyst-menu-check' : 'analyst-menu-check hidden'} viewBox="0 0 16 16" aria-hidden="true">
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
