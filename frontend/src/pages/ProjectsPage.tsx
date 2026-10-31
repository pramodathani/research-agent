import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router';

import { apiClient } from '../api/apiClient';
import { gatewayAddress } from '../api/gatewayAddress';
import type { ProjectStageDescription, ProjectSummary, WebsiteSummary } from '../api/types';
import { ConfirmDialog } from '../components/ConfirmDialog';
import { useLiveEvents } from '../hooks/useLiveEvents';
import { usePolled } from '../hooks/usePolled';
import { selectedResearchAnalystStore } from '../layout/selectedResearchAnalystStore';
import { formatter } from '../utilities/formatter';

const PROJECTS_REFRESH_MILLISECONDS = 30000;
const REFRESH_KINDS = new Set([
  'project_stage',
  'user_request',
  'user_response',
  'research_analyst_created',
  'research_analyst_retired',
]);

/**
 * The Projects page: every research project with the ten stages it moves through, where it stands, and any gate waiting for the user's approval.
 * @returns The page.
 */
export function ProjectsPage() {
  const projects = usePolled(() => apiClient.projects(), PROJECTS_REFRESH_MILLISECONDS);
  const events = useLiveEvents();
  const lastEvent = events.length > 0 ? events[events.length - 1] : null;
  const refreshProjects = projects.refresh;

  useEffect(() => {
    if (lastEvent !== null && REFRESH_KINDS.has(lastEvent.kind)) {
      void refreshProjects();
    }
  }, [
    lastEvent,
    refreshProjects,
  ]);

  if (projects.data === null) {
    return <p className="muted">{projects.error ?? 'Loading the projects…'}</p>;
  }
  const stages = projects.data.stages;
  const active = projects.data.projects.filter((project) => !project.retired);
  const retired = projects.data.projects.filter((project) => project.retired);

  return (
    <div className="page">
      <div className="page-header">
        <h1>Projects</h1>
        <p className="muted">Every project moves through ten stages. The Research Analyst works on its own between them, and waits for your approval at the three gates: the India plan, publishing and the hand-off to trading-agent.</p>
      </div>
      {projects.data.website !== null && <WebsitePanel website={projects.data.website} />}
      {active.length === 0 && <p className="muted">No project yet. Create a Research Analyst for a paper on the Research Analysts page, and its project starts here at Intake.</p>}
      <div className="project-list">
        {active.map((project) => (
          <ProjectCard key={project.research_analyst} project={project} stages={stages} onChanged={refreshProjects} />
        ))}
      </div>
      {retired.length > 0 && (
        <section className="panel retired-research-analysts">
          <h2>Retired projects</h2>
          <ul className="retired-list">
            {retired.map((project) => (
              <li key={project.research_analyst} className="retired-item">
                <div className="retired-text">
                  <strong>{project.research_analyst}</strong> <span className="muted small">stopped at {project.stage_title ?? project.stage}</span>
                  <p className="research-analyst-project small">{project.project}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>
      )}
      {projects.error !== null && <p className="error-text small">Could not read the projects: {projects.error}</p>}
    </div>
  );
}

/** What the website panel is given. */
interface WebsitePanelProperties {
  website: WebsiteSummary;
}

/**
 * The user's own website: its address, how many studies it has, and the private visitor report.
 * @param properties - The website.
 * @returns The panel.
 */
function WebsitePanel({ website }: WebsitePanelProperties) {
  const paperWords = website.paper_count === 1 ? '1 published study' : `${website.paper_count} published studies`;
  return (
    <section className="panel website-panel">
      <h2>Your website</h2>
      <p className="small">
        <a href={website.address} target="_blank" rel="noreferrer">
          {website.address}
        </a>{' '}
        <span className="muted">has {paperWords}.</span>
      </p>
      {website.visitors_path !== null ? (
        <p className="small">
          <a className="button-link" href={gatewayAddress.url(website.visitors_path)} target="_blank" rel="noreferrer">
            Visitors
          </a>{' '}
          {website.visitors_updated_at !== null && <span className="muted">updated {formatter.dayTime(website.visitors_updated_at)}</span>}
        </p>
      ) : (
        <p className="small muted">The visitor report appears here once the web server has logged its first visit.</p>
      )}
    </section>
  );
}

/** What a project card is given. */
interface ProjectCardProperties {
  project: ProjectSummary;
  stages: ProjectStageDescription[];
  onChanged: () => Promise<void>;
}

/**
 * One project: its stage strip, where it stands, a waiting gate, a way to move it, and its history.
 * @param properties The project, the stages and what to call after a change.
 * @returns The card.
 */
function ProjectCard(properties: ProjectCardProperties) {
  const { project, stages } = properties;
  const navigate = useNavigate();
  const [chosenStage, setChosenStage] = useState(project.stage);
  const [confirming, setConfirming] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const titleByName = new Map(stages.map((stage) => [stage.name, stage.title]));
  const current = stages.find((stage) => stage.name === project.stage);

  /**
   * Shows the Research Analyst's chat, where its gate card waits.
   */
  function openChat(): void {
    selectedResearchAnalystStore.choose(project.research_analyst);
    void navigate('/chat');
  }

  return (
    <article className="project-card">
      <header className="project-card-header">
        <h2>{project.research_analyst}</h2>
        {project.waiting_gate_request !== null && <span className="state-badge gate-waiting">waiting for your approval</span>}
        {!project.running && <span className="muted small">not running</span>}
      </header>
      <p className="research-analyst-project">{project.project}</p>
      {project.source && <p className="small muted">Source: {project.source}</p>}
      <ol className="stage-strip" aria-label="The project's stages">
        {stages.map((stage, index) => {
          const position = index + 1;
          let state = 'upcoming';
          if (project.position !== null && position < project.position) {
            state = 'done';
          } else if (position === project.position) {
            state = 'current';
          }
          const skipped = stage.name === 'handoff' && project.tradeable === false && state !== 'current';
          if (skipped) {
            state = 'skipped';
          }
          return (
            <li key={stage.name} className={`stage-step ${state}${stage.gate ? ' gate' : ''}`} title={`${position}. ${stage.title}: ${stage.summary}${stage.gate ? ' (a gate: waits for your approval)' : ''}${skipped ? ' (skipped: the paper cannot become a trading or investment strategy)' : ''}`}>
              <span className="stage-number">{position}</span>
              <span className="stage-name">{stage.title}</span>
            </li>
          );
        })}
      </ol>
      <p className="small">
        Stage {project.position ?? '?'} of {stages.length}, <strong>{project.stage_title ?? project.stage}</strong>
        {current && <span className="muted">: {current.summary}, {current.work_kind === 'planning' ? 'a planning stage' : 'a coding stage'}</span>}
        {project.stage_started_at && <span className="muted">, since {formatter.dayTime(project.stage_started_at)}</span>}
      </p>
      <p className="small muted">
        {project.tradeable === null && 'Whether the paper can become a trading or investment strategy is decided at the Adapt to India stage.'}
        {project.tradeable === true && 'The paper can become a trading or investment strategy, so the project goes through Hand-off to trading-agent.'}
        {project.tradeable === false && 'The paper cannot become a trading or investment strategy, so the project skips Hand-off.'}
      </p>
      {project.waiting_gate_request !== null && (
        <div className="notice gate-notice">
          The Research Analyst has finished the {project.stage_title} stage and is waiting for your approval. Its gate card is in the chat.
          <button className="primary" type="button" onClick={openChat}>
            Open the gate card
          </button>
        </div>
      )}
      <footer className="project-card-buttons">
        <button type="button" onClick={openChat}>
          Chat
        </button>
        {project.preview_path !== null && (
          <a className="button-link" href={gatewayAddress.url(project.preview_path)} target="_blank" rel="noreferrer">
            Site preview
          </a>
        )}
        {project.published_address !== null && (
          <a className="button-link" href={project.published_address} target="_blank" rel="noreferrer">
            Published page
          </a>
        )}
        <span className="spacer" />
        <label className="small muted" htmlFor={`stage-${project.research_analyst}`}>
          Move to
        </label>
        <select id={`stage-${project.research_analyst}`} value={chosenStage} onChange={(event) => setChosenStage(event.target.value)}>
          {stages.map((stage, index) => (
            <option key={stage.name} value={stage.name}>
              {index + 1}. {stage.title}
            </option>
          ))}
        </select>
        <button type="button" disabled={chosenStage === project.stage} onClick={() => setConfirming(true)}>
          Move
        </button>
      </footer>
      {project.history.length > 0 && (
        <div className="project-history">
          <button type="button" className="link-button small" onClick={() => setHistoryOpen(!historyOpen)}>
            {historyOpen ? 'Hide' : 'Show'} the stage history ({project.history.length})
          </button>
          {historyOpen && (
            <ul className="small">
              {project.history.map((change) => (
                <li key={change.at + change.to_stage}>
                  <span className="mono muted">{formatter.dayTime(change.at)}</span> {change.from_stage === null ? '' : `${titleByName.get(change.from_stage) ?? change.from_stage} → `}
                  <strong>{titleByName.get(change.to_stage) ?? change.to_stage}</strong>, by {change.by === 'user' ? 'you' : 'the Research Analyst'}
                  {change.reason && <span className="muted">: {change.reason}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {confirming && (
        <ConfirmDialog
          title={`Move ${project.research_analyst} to ${titleByName.get(chosenStage) ?? chosenStage}?`}
          explanation="The Research Analyst sees its new stage from its next turn and works on that stage from then on. Moving past a gate counts as approving it."
          confirmLabel="Move"
          onConfirm={async (reason) => {
            await apiClient.setProjectStage(project.research_analyst, chosenStage, reason);
            await properties.onChanged();
          }}
          onClose={() => setConfirming(false)}
        />
      )}
    </article>
  );
}
