/** One event from the gateway's event bus, as the journal and the live stream carry it. */
export interface AgentEvent {
  kind: string;
  analyst: string | null;
  payload: Record<string, unknown>;
  created_at: string;
}

/** A file sent with a chat message, as the gateway stores it. */
export interface Attachment {
  attachment_id: string;
  analyst: string;
  kind: 'image' | 'document';
  file_name: string;
  media_type: string;
  size_bytes: number;
  analyst_path: string;
  text_analyst_path: string | null;
  text_characters: number | null;
  page_count: number | null;
  problem: string;
  created_at: string;
}

/** One analyst's state, as GET /api/analysts describes it. */
export interface AnalystSummary {
  name: string;
  state: string;
  paused: boolean;
  queued: number;
  models: string[];
  preferred_model: string | null;
  last_model: string | null;
  session_id: string | null;
  exchanges: number;
  backends?: AnalystBackend[];
  persona?: string | null;
}

/** One backend an analyst can use, and the model behind it. */
export interface AnalystBackend {
  name: string;
  kind: string;
  model: string;
  active_model: string | null;
  other_models: string[];
}

/** One part of a context window, such as the messages or the free space. */
export interface ContextCategory {
  name: string;
  tokens: number;
  deferred: boolean;
}

/** How full one backend's context window is. */
export interface ContextUsage {
  backend: string;
  model: string;
  total_tokens: number;
  context_window: number;
  categories: ContextCategory[];
  measured: boolean;
  recorded_at: string;
}

/** The answer of GET /api/analysts/{analyst}/context. */
export interface ContextDocument {
  analyst: string;
  usage: ContextUsage | null;
  tools: string[];
}

/** The answer of GET /api/analysts. */
export interface AnalystsDocument {
  analysts: AnalystSummary[];
}

/** One analyst's record, as GET /api/analyst-records describes it: what it works on, and whether it is retired or running. */
export interface AnalystRecord {
  name: string;
  project: string;
  source: string;
  created_at: string;
  retired: boolean;
  backend_order: string[];
  running?: boolean;
  stage?: string | null;
}

/** One of the ten stages every research project moves through. */
export interface ProjectStageDescription {
  name: string;
  title: string;
  summary: string;
  gate: boolean;
  work_kind: 'planning' | 'coding';
}

/** One change of a project's stage, from its history. */
export interface StageChange {
  at: string;
  from_stage: string | null;
  to_stage: string;
  by: 'analyst' | 'user';
  reason: string;
}

/** One project analyst's project and where it stands. */
export interface ProjectSummary {
  analyst: string;
  project: string;
  source: string;
  retired: boolean;
  running: boolean;
  stage: string;
  stage_title: string | null;
  position: number | null;
  gate: boolean;
  stage_started_at: string;
  tradeable: boolean | null;
  waiting_gate_request: string | null;
  history: StageChange[];
  preview_path: string | null;
}

/** The answer of GET /api/projects. */
export interface ProjectsDocument {
  stages: ProjectStageDescription[];
  projects: ProjectSummary[];
}

/** The answer of GET /api/analyst-records. */
export interface AnalystRecordsDocument {
  records: AnalystRecord[];
}

/** The body of POST /api/analysts, which creates an analyst and starts it. */
export interface NewAnalyst {
  name: string;
  project: string;
  source: string;
  instructions: string;
  introduce: boolean;
}

/** The answer of a journal route. */
export interface JournalDocument {
  day: string;
  events: AgentEvent[];
}

/** One session in an analyst's list. */
export interface SessionEntry {
  session_id: string;
  exchanges: number;
}

/** One finished turn in a session's log. */
export interface Exchange {
  trigger_text: string;
  answer: string;
  backend_name: string;
  finished_at: string;
}

/** One day's summary, written at the rollover. */
export interface DailySummary {
  date: string;
  text: string;
}

/** One of the analyst's notes files. */
export interface NotesFile {
  file: string;
  text: string;
}

/** One session search hit. */
export interface SearchHit {
  day: string;
  kind: string;
  snippet: string;
}

/** One file the user may edit. */
export interface EditableFile {
  name: string;
  analyst: string | null;
  exists: boolean;
  characters: number;
}

/** One proposed change to a user file, with the difference it would make. */
export interface Proposal {
  proposal_id: string;
  analyst: string;
  file_name: string;
  content: string;
  reason: string;
  created_at: string;
  status: string;
  difference: string;
}

/** One scheduled job, with its next runs. */
export interface CronJob {
  job_id: string;
  name: string;
  kind: string;
  schedule: string | null;
  run_at: string | null;
  text: string;
  target: string;
  deliver_url: string | null;
  created_by: string;
  created_at: string;
  description: string;
  next_runs: string[];
  last_run?: string | null;
}

/** One recorded run or skip of a job. */
export interface CronRun {
  at: string;
  job_id: string;
  name: string;
  outcome: string;
  detail: string;
}

/** The body of a new job. */
export interface NewJob {
  name: string;
  schedule: string | null;
  run_at: string | null;
  instructions: string | null;
  command: string | null;
}

/** One skill the analyst can use, with how often it was used. */
export interface SkillEntry {
  name: string;
  description: string;
  origin: string;
  uses: number;
  troubled_uses: number;
  last_used: string | null;
}

/** One skill hidden because something it needs is missing. */
export interface HiddenSkillEntry {
  name: string;
  description: string;
  origin: string;
  missing: string[];
}

/** One subagent definition. */
export interface SubagentEntry {
  name: string;
  description: string;
  tools: string[] | null;
  models: string[] | null;
  maximum_turns: number;
  timeout_seconds: number;
  path: string;
}

/** One MCP server's state. */
export interface McpServerEntry {
  name: string;
  type: string;
  state: string;
  error: string;
  tools: string[];
}

/** One installed package. */
export interface PackageEntry {
  name: string;
  version: string;
  description: string;
  skills: string[];
  agents: string[];
  mcp_servers: string[];
  hooks: string[];
  has_app: boolean;
}

/** One checkpoint of an analyst's own files. */
export interface CheckpointEntry {
  checkpoint_id: string;
  created_at: string;
  reason: string;
}

/** One backend's usage today on one analyst. */
export interface BackendUsage {
  calls: number;
  prompt_tokens: number;
  completion_tokens: number;
  cache_read_tokens: number;
  api_equivalent_cost_usd: number;
  cost_usd?: number;
}

/** The answer of GET /api/usage. */
export interface UsageDocument {
  analysts: Record<string, Record<string, BackendUsage>>;
  rate_limits: Record<string, Record<string, unknown>>;
}

/** A phone running the Android app that receives push notifications. */
export interface PhoneDevice {
  device_id: string;
  name: string;
  registered_at: string;
}

/** Whether push notifications are on, and the registered phones. */
export interface DevicesDocument {
  enabled: boolean;
  problem: string;
  devices: PhoneDevice[];
}

/** A Telegram chat the analysts obey. */
export interface PairedChat {
  chat_id: number;
  name: string;
  paired_at: string;
  analyst: string;
}

/** A Telegram chat waiting for its code to be approved. */
export interface PendingPairing {
  code: string;
  chat_id: number;
  name: string;
  requested_at: string;
}

/** Telegram's state, as GET /api/channels gives it. */
export interface TelegramStatus {
  enabled: boolean;
  token_present: boolean;
  state: string;
  error: string;
  username: string;
  default_analyst: string;
  notifications: string[];
  paired: PairedChat[];
  pending: PendingPairing[];
}

/** One package's web app, with whether it answers and its unit's state. */
export interface AppEntry {
  package: string;
  error: string;
  title: string;
  description: string;
  url: string | null;
  open_in: 'frame' | 'tab';
  unit: string | null;
  healthy: boolean;
  health_detail: string;
  unit_state: { load_state: string; active_state: string; sub_state: string } | null;
  unit_error: string;
}

/** One choice in an analyst's question. */
export interface RequestOption {
  label: string;
  description: string;
  preview: string | null;
}

/** One question in an analyst's question request. */
export interface RequestQuestion {
  question: string;
  header: string;
  options: RequestOption[];
  multi_select: boolean;
}

/** The user's answer to one question. */
export interface QuestionAnswer {
  selected: string[];
  other: string;
}

/** One slash command or skill an analyst accepts, for the composer's command menu. */
export interface AnalystCommand {
  name: string;
  usage: string;
  description: string;
  kind: 'command' | 'skill';
  runs: 'at_once' | 'beside' | 'queued';
}

/** An analyst's slash commands and usable skills. */
export interface CommandsDocument {
  analyst: string;
  commands: AnalystCommand[];
}

/** An analyst's question, plan or permission request to the user. */
export interface UserRequest {
  request_id: string;
  analyst: string;
  kind: 'question' | 'plan' | 'permission';
  content: {
    questions?: RequestQuestion[];
    title?: string;
    plan?: string;
    tool_name?: string;
    arguments?: Record<string, unknown>;
    details?: string;
    always_allow_offered?: boolean;
    gate?: string;
    reason?: string;
  };
  created_at: string;
  status: 'pending' | 'answered' | 'dismissed' | 'expired';
  response: {
    answers?: QuestionAnswer[];
    decision?: string;
    feedback?: string;
    reason?: string;
    result?: string;
    result_is_error?: boolean;
  } | null;
  responded_at: string | null;
  responded_via: string | null;
  expires_at: string | null;
}

/** A standing permission: an analyst may use a tool without asking. */
export interface PermissionGrant {
  analyst: string;
  tool_name: string;
  granted_at: string;
}
