import { useCallback, useEffect, useMemo, useState } from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router';

import { apiClient } from '../api/apiClient';
import { tokenStore } from '../auth/tokenStore';
import { useCloseOnBack } from '../hooks/useCloseOnBack';
import { useConnectionState, useLiveEvents } from '../hooks/useLiveEvents';
import { usePolled } from '../hooks/usePolled';
import { sidePanelStore, useSidePanelOpen } from '../sidePanel/sidePanelStore';
import { pushRegistration } from '../utilities/pushRegistration';
import { themeController } from '../utilities/themeController';
import { ResearchAnalystMenu } from './ResearchAnalystMenu';
import { ResearchAnalystsContext } from './researchAnalystsContext';
import { selectedResearchAnalystStore, useSelectedResearchAnalyst } from './selectedResearchAnalystStore';

const RESEARCH_ANALYSTS_REFRESH_MILLISECONDS = 5000;
const APPS_REFRESH_MILLISECONDS = 30000;
const STATE_CHANGING_KINDS = new Set([
  'trigger_received',
  'turn_started',
  'turn_finished',
  'session_started',
  'backend_switch',
  'research_analyst_created',
  'research_analyst_retired',
  'research_analyst_sleeping',
]);
const CONNECTION_WORDS = {
  open: 'Live',
  connecting: 'Connecting…',
  closed: 'Reconnecting…',
};

/**
 * The frame around every page: the sidebar, the header with the Research Analyst switcher, and the page itself.
 *
 * On a phone the sidebar becomes a drawer that slides in from the left when the menu button is pressed, as in the Claude app.
 * @returns The layout.
 */
export function AppLayout() {
  const research_analysts = usePolled(() => apiClient.research_analysts(), RESEARCH_ANALYSTS_REFRESH_MILLISECONDS);
  const apps = usePolled(() => apiClient.apps(), APPS_REFRESH_MILLISECONDS);
  const selectedResearchAnalyst = useSelectedResearchAnalyst();
  const connection = useConnectionState();
  const events = useLiveEvents();
  const location = useLocation();
  const navigate = useNavigate();
  const panelOpen = useSidePanelOpen();
  const [theme, setTheme] = useState(themeController.current());
  const [drawerOpen, setDrawerOpen] = useState(false);
  const closeDrawer = useCallback(() => setDrawerOpen(false), []);
  const lastEvent = events.length > 0 ? events[events.length - 1] : null;
  const refreshResearchAnalysts = research_analysts.refresh;

  useCloseOnBack(drawerOpen, closeDrawer);

  useEffect(() => {
    void pushRegistration.register();
    return pushRegistration.onOpen((researchAnalystName) => {
      selectedResearchAnalystStore.choose(researchAnalystName);
      void navigate('/chat');
    });
  }, [
    navigate,
  ]);

  useEffect(() => {
    setDrawerOpen(false);
  }, [
    location.pathname,
  ]);

  useEffect(() => {
    if (lastEvent !== null && STATE_CHANGING_KINDS.has(lastEvent.kind)) {
      void refreshResearchAnalysts();
    }
  }, [
    lastEvent,
    refreshResearchAnalysts,
  ]);

  const researchAnalystNames = useMemo(() => {
    const names = [];
    for (const research_analyst of research_analysts.data?.research_analysts ?? []) {
      names.push(research_analyst.name);
    }
    return names;
  }, [
    research_analysts.data,
  ]);

  useEffect(() => {
    if (researchAnalystNames.length > 0 && !researchAnalystNames.includes(selectedResearchAnalystStore.current())) {
      selectedResearchAnalystStore.choose(researchAnalystNames[0]);
    }
  }, [
    researchAnalystNames,
  ]);

  const contextValue = useMemo(
    () => ({
      document: research_analysts.data,
      error: research_analysts.error,
      refresh: refreshResearchAnalysts,
    }),
    [
      research_analysts.data,
      research_analysts.error,
      refreshResearchAnalysts,
    ],
  );

  return (
    <ResearchAnalystsContext.Provider value={contextValue}>
      <div className={drawerOpen ? 'app drawer-open' : 'app'}>
        {drawerOpen && <div className="drawer-backdrop" onClick={closeDrawer} aria-hidden="true" />}
        <nav className="sidebar">
          <div className="brand">
            <img src="/favicon.svg" alt="" />
            research-agent
          </div>
          <div className="nav-section">Work</div>
          <NavLink className="nav-link" to="/research-analysts">
            Research Analysts
          </NavLink>
          <NavLink className="nav-link" to="/projects">
            Projects
          </NavLink>
          <NavLink className="nav-link" to="/chat">
            Chat
          </NavLink>
          <NavLink className="nav-link" to="/activity">
            Activity
          </NavLink>
          <div className="nav-section">Memory</div>
          <NavLink className="nav-link" to="/sessions">
            Sessions
          </NavLink>
          <NavLink className="nav-link" to="/files">
            Files
          </NavLink>
          <NavLink className="nav-link" to="/checkpoints">
            Checkpoints
          </NavLink>
          <div className="nav-section">Automation</div>
          <NavLink className="nav-link" to="/cron">
            Schedule
          </NavLink>
          <NavLink className="nav-link" to="/skills">
            Skills
          </NavLink>
          <NavLink className="nav-link" to="/extensions">
            Extensions
          </NavLink>
          <div className="nav-section">System</div>
          <NavLink className="nav-link" to="/models">
            Models
          </NavLink>
          <NavLink className="nav-link" to="/channels">
            Channels
          </NavLink>
          <NavLink className="nav-link" to="/settings">
            Settings
          </NavLink>
          {(apps.data ?? []).length > 0 && <div className="nav-section">Apps</div>}
          {(apps.data ?? []).map((app) => (
            <NavLink key={app.package} className="nav-link app-link" to={`/apps/${app.package}`} title={app.description}>
              <span className={app.healthy ? 'health-dot up' : 'health-dot down'} />
              {app.title}
            </NavLink>
          ))}
          <div className="sidebar-footer">
            <button
              type="button"
              onClick={() => setTheme(themeController.toggle())}
            >
              {theme === 'dark' ? 'Light theme' : 'Dark theme'}
            </button>
            <button type="button" onClick={() => tokenStore.clear()}>
              Forget token
            </button>
          </div>
        </nav>
        <header className="header">
          <button type="button" className="icon-button menu-button" onClick={() => setDrawerOpen(true)} aria-label="Open the menu" title="Open the menu">
            <svg viewBox="0 0 16 16" aria-hidden="true">
              <path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h7" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
            </svg>
          </button>
          <div className="research-analyst-switcher">
            <span className="muted small">Research Analyst</span>
            <ResearchAnalystMenu research_analysts={research_analysts.data?.research_analysts ?? []} selectedResearchAnalyst={selectedResearchAnalyst} />
          </div>
          <span className="spacer" />
          {research_analysts.error !== null && <span className="error-text small gateway-error">Gateway: {research_analysts.error}</span>}
          <span className="connection">
            <span className={`connection-dot ${connection}`} title={CONNECTION_WORDS[connection]} />
            <span className="connection-words">{CONNECTION_WORDS[connection]}</span>
          </span>
          {location.pathname === '/chat' && (
            <button
              type="button"
              className={panelOpen ? 'icon-button pressed' : 'icon-button'}
              onClick={() => sidePanelStore.toggleOpen()}
              aria-pressed={panelOpen}
              aria-label={panelOpen ? 'Hide the details panel' : 'Show the details panel'}
              title={panelOpen ? 'Hide the details panel' : 'Show the details panel'}
            >
              <svg viewBox="0 0 16 16" aria-hidden="true">
                <rect x="2" y="2.5" width="12" height="11" rx="2" fill="none" stroke="currentColor" strokeWidth="1.3" />
                <path d="M10 2.5v11" stroke="currentColor" strokeWidth="1.3" />
              </svg>
            </button>
          )}
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </ResearchAnalystsContext.Provider>
  );
}
