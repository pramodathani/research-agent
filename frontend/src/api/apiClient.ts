import { tokenStore } from '../auth/tokenStore';
import { gatewayAddress } from './gatewayAddress';
import type {
  AppEntry,
  Attachment,
  CheckpointEntry,
  CommandsDocument,
  ContextDocument,
  CronJob,
  CronRun,
  DailySummary,
  ResearchAnalystRecord,
  ResearchAnalystRecordsDocument,
  ResearchAnalystSummary,
  ResearchAnalystsDocument,
  DevicesDocument,
  EditableFile,
  Exchange,
  HiddenSkillEntry,
  JournalDocument,
  McpServerEntry,
  NewResearchAnalyst,
  NewJob,
  NotesFile,
  PackageEntry,
  PermissionGrant,
  PhoneDevice,
  ProjectSummary,
  ProjectsDocument,
  Proposal,
  QuestionAnswer,
  SearchHit,
  SessionEntry,
  SkillEntry,
  SubagentEntry,
  TelegramStatus,
  UsageDocument,
  UserRequest,
} from './types';

/** An error answer from the gateway, with its status code and explanation. */
export class ApiError extends Error {
  readonly statusCode: number;

  /**
   * Creates the error.
   * @param statusCode The HTTP status code.
   * @param message The gateway's explanation.
   */
  constructor(statusCode: number, message: string) {
    super(message);
    this.statusCode = statusCode;
  }
}

/** Calls the gateway's API with the access token. */
export class ApiClient {
  /**
   * Checks a token by asking for the Research Analysts with it.
   * @param token The token to check.
   * @param address The gateway to ask, or the saved one when left out.
   * @returns True when the gateway accepts it.
   */
  async isAccepted(token: string, address?: string): Promise<boolean> {
    const response = await fetch(gatewayAddress.url('/api/research-analysts', address), {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.ok;
  }

  /**
   * Every Research Analyst's state.
   * @returns The Research Analysts.
   */
  research_analysts(): Promise<ResearchAnalystsDocument> {
    return this.request<ResearchAnalystsDocument>('GET', '/api/research-analysts');
  }

  /**
   * Every Research Analyst's record, retired ones included.
   * @returns The records, oldest first, each with whether the Research Analyst is running now.
   */
  researchAnalystRecords(): Promise<ResearchAnalystRecordsDocument> {
    return this.request<ResearchAnalystRecordsDocument>('GET', '/api/research-analyst-records');
  }

  /**
   * The ten project stages and every project Research Analyst's stage, history and waiting gate card.
   * @returns The stages and the projects, oldest first.
   */
  projects(): Promise<ProjectsDocument> {
    return this.request<ProjectsDocument>('GET', '/api/projects');
  }

  /**
   * Puts a Research Analyst's project in any stage, forwards or back.
   * @param researchAnalystName The Research Analyst.
   * @param stage The stage's short name, such as "data".
   * @param reason Why, which the stage history keeps.
   * @returns The project afterwards.
   * @throws ApiError when there is no such Research Analyst or stage.
   */
  setProjectStage(researchAnalystName: string, stage: string, reason: string): Promise<ProjectSummary> {
    return this.request<ProjectSummary>('POST', `/api/projects/${researchAnalystName}/stage`, {
      stage,
      reason,
    });
  }

  /**
   * Creates a Research Analyst and starts it.
   * @param research_analyst The new Research Analyst's name, project, source and instructions.
   * @returns Its record.
   * @throws ApiError with the gateway's reason when the name is invalid or taken or the project is empty.
   */
  createResearchAnalyst(research_analyst: NewResearchAnalyst): Promise<ResearchAnalystRecord> {
    return this.request<ResearchAnalystRecord>('POST', '/api/research-analysts', research_analyst);
  }

  /**
   * Stops a Research Analyst and marks it retired; its files, memory and study stay.
   * @param researchAnalystName The Research Analyst.
   * @returns Its record, now retired.
   * @throws ApiError when it is not running or is the last running Research Analyst.
   */
  retireResearchAnalyst(researchAnalystName: string): Promise<ResearchAnalystRecord> {
    return this.request<ResearchAnalystRecord>('POST', `/api/research-analysts/${researchAnalystName}/retire`);
  }

  /**
   * Brings a retired Research Analyst back with its memory and sessions.
   * @param researchAnalystName The Research Analyst.
   * @returns Its record.
   * @throws ApiError when there is no such retired Research Analyst.
   */
  restoreResearchAnalyst(researchAnalystName: string): Promise<ResearchAnalystRecord> {
    return this.request<ResearchAnalystRecord>('POST', `/api/research-analysts/${researchAnalystName}/restore`);
  }

  /**
   * The Research Analysts' questions, plans and permission requests.
   * @param status "pending" for those waiting, or "all".
   * @returns The requests, oldest first.
   */
  async requests(status: 'pending' | 'all' = 'pending'): Promise<UserRequest[]> {
    const document = await this.request<{ requests: UserRequest[] }>('GET', `/api/requests?status=${status}`);
    return document.requests;
  }

  /**
   * Answers a Research Analyst's questions.
   * @param requestId The request.
   * @param answers One answer per question, in order.
   * @returns The answered request.
   */
  answerQuestions(requestId: string, answers: QuestionAnswer[]): Promise<UserRequest> {
    return this.request<UserRequest>('POST', `/api/requests/${requestId}/answer`, {
      answers,
    });
  }

  /**
   * Approves a Research Analyst's plan, or asks for changes.
   * @param requestId The request.
   * @param decision "approve" or "revise".
   * @param feedback What should change, or a note with an approval.
   * @returns The decided request.
   */
  decidePlan(requestId: string, decision: 'approve' | 'revise', feedback: string): Promise<UserRequest> {
    return this.request<UserRequest>('POST', `/api/requests/${requestId}/plan`, {
      decision,
      feedback,
    });
  }

  /**
   * Allows a held call once or always, which runs it, or denies it.
   * @param requestId The request.
   * @param decision "allow_once", "always_allow" or "deny".
   * @param reason Why it was denied, or a note; may be empty.
   * @returns The decided request, with the call's result when it ran.
   */
  decidePermission(requestId: string, decision: 'allow_once' | 'always_allow' | 'deny', reason: string): Promise<UserRequest> {
    return this.request<UserRequest>('POST', `/api/requests/${requestId}/permission`, {
      decision,
      reason,
    });
  }

  /**
   * The standing "Always allow" permissions.
   * @returns The grants, oldest first.
   */
  async permissionGrants(): Promise<PermissionGrant[]> {
    const document = await this.request<{ grants: PermissionGrant[] }>('GET', '/api/permissions');
    return document.grants;
  }

  /**
   * Makes a Research Analyst ask again before using a tool.
   * @param research_analyst The Research Analyst.
   * @param toolName The tool.
   * @returns Whether a grant was removed.
   */
  revokePermission(research_analyst: string, toolName: string): Promise<{ revoked: boolean }> {
    return this.request('POST', '/api/permissions/revoke', {
      research_analyst,
      tool_name: toolName,
    });
  }

  /**
   * Closes a Research Analyst's request without answering it.
   * @param requestId The request.
   * @returns The dismissed request.
   */
  dismissRequest(requestId: string): Promise<UserRequest> {
    return this.request<UserRequest>('POST', `/api/requests/${requestId}/dismiss`);
  }

  /**
   * Tries one backend first from now on, optionally with another of its provider's models, or returns to the configured order.
   * @param researchAnalystName The Research Analyst.
   * @param backendName The backend, or null for the configured order.
   * @param model Another model the backend offers, or null for its configured one.
   * @returns The Research Analyst's state afterwards.
   */
  chooseModel(researchAnalystName: string, backendName: string | null, model: string | null = null): Promise<ResearchAnalystSummary> {
    return this.request<ResearchAnalystSummary>('POST', `/api/research-analysts/${researchAnalystName}/model`, {
      backend: backendName,
      model,
    });
  }

  /**
   * How full a Research Analyst's context window is, and which tools it has.
   * @param researchAnalystName The Research Analyst.
   * @returns The latest snapshot, or null usage before the first turn, and the tool names.
   */
  researchAnalystContext(researchAnalystName: string): Promise<ContextDocument> {
    return this.request<ContextDocument>('GET', `/api/research-analysts/${researchAnalystName}/context`);
  }

  /**
   * A Research Analyst's slash commands and usable skills, as /help lists them.
   * @param researchAnalystName The Research Analyst.
   * @returns The Research Analyst and its command entries.
   */
  researchAnalystCommands(researchAnalystName: string): Promise<CommandsDocument> {
    return this.request<CommandsDocument>('GET', `/api/research-analysts/${researchAnalystName}/commands`);
  }

  /**
   * Sends a message or slash command to a Research Analyst, with files uploaded beforehand.
   * @param researchAnalystName The Research Analyst.
   * @param text The message; may be empty when files are attached.
   * @param attachmentIds The uploads to send with it.
   * @returns The new trigger's id.
   */
  sendMessage(researchAnalystName: string, text: string, attachmentIds: string[] = []): Promise<{ trigger_id: string }> {
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/messages`, {
      text,
      attachment_ids: attachmentIds,
    });
  }

  /**
   * Uploads one file for a Research Analyst, to send with a message.
   * @param researchAnalystName The Research Analyst.
   * @param file The file.
   * @returns The stored attachment.
   */
  uploadAttachment(researchAnalystName: string, file: File): Promise<Attachment> {
    const form = new FormData();
    form.append('file', file, file.name);
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/attachments`, form);
  }

  /**
   * Fetches an uploaded file, to show a picture or open a document.
   * @param researchAnalystName The Research Analyst.
   * @param attachmentId The upload.
   * @returns The file's contents.
   */
  async attachmentFile(researchAnalystName: string, attachmentId: string): Promise<Blob> {
    const response = await fetch(gatewayAddress.url(`/api/research-analysts/${researchAnalystName}/attachments/${attachmentId}`), {
      headers: {
        Authorization: `Bearer ${tokenStore.current() ?? ''}`,
      },
    });
    if (!response.ok) {
      throw new ApiError(response.status, await this.explain(response));
    }
    return response.blob();
  }

  /**
   * Fetches a picture in a Research Analyst's folder, such as a screenshot shown in a tool's card.
   * @param researchAnalystName The Research Analyst.
   * @param picturePath The picture's path relative to the Research Analyst folder.
   * @returns The picture.
   */
  async researchAnalystPicture(researchAnalystName: string, picturePath: string): Promise<Blob> {
    const encodedPath = picturePath.split('/').map(encodeURIComponent).join('/');
    const response = await fetch(gatewayAddress.url(`/api/research-analysts/${researchAnalystName}/pictures/${encodedPath}`), {
      headers: {
        Authorization: `Bearer ${tokenStore.current() ?? ''}`,
      },
    });
    if (!response.ok) {
      throw new ApiError(response.status, await this.explain(response));
    }
    return response.blob();
  }

  /**
   * Pauses a Research Analyst.
   * @param researchAnalystName The Research Analyst.
   * @returns The Research Analyst's new state.
   */
  pause(researchAnalystName: string): Promise<ResearchAnalystSummary> {
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/pause`);
  }

  /**
   * Resumes a Research Analyst.
   * @param researchAnalystName The Research Analyst.
   * @returns The Research Analyst's new state.
   */
  resume(researchAnalystName: string): Promise<ResearchAnalystSummary> {
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/resume`);
  }

  /**
   * One Research Analyst's journal for a day.
   * @param researchAnalystName The Research Analyst.
   * @param limit The most events.
   * @returns The day's events, oldest first.
   */
  researchAnalystJournal(researchAnalystName: string, limit: number): Promise<JournalDocument> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/journal?limit=${limit}`);
  }

  /**
   * Every Research Analyst's journal for today, merged, plus the gateway's own.
   * @param researchAnalystNames The Research Analysts.
   * @param limit The most events per Research Analyst.
   * @returns The events, oldest first.
   */
  async allJournals(researchAnalystNames: string[], limit: number): Promise<JournalDocument> {
    const documents = [];
    for (const researchAnalystName of researchAnalystNames) {
      documents.push(this.researchAnalystJournal(researchAnalystName, limit));
    }
    documents.push(this.request<JournalDocument>('GET', `/api/journal?limit=${limit}`));
    const answers = await Promise.all(documents);
    const events = [];
    for (const answer of answers) {
      events.push(...answer.events);
    }
    events.sort((first, second) => first.created_at.localeCompare(second.created_at));
    return {
      day: answers[0]?.day ?? '',
      events,
    };
  }

  /**
   * One Research Analyst's sessions.
   * @param researchAnalystName The Research Analyst.
   * @returns The current session and every session with its size.
   */
  sessions(researchAnalystName: string): Promise<{ current: string | null; sessions: SessionEntry[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/sessions`);
  }

  /**
   * One session's exchanges.
   * @param researchAnalystName The Research Analyst.
   * @param sessionId The session.
   * @returns The exchanges, oldest first.
   */
  session(researchAnalystName: string, sessionId: string): Promise<{ session_id: string; exchanges: Exchange[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/sessions/${sessionId}`);
  }

  /**
   * One Research Analyst's daily summaries.
   * @param researchAnalystName The Research Analyst.
   * @returns The summaries, newest first.
   */
  summaries(researchAnalystName: string): Promise<{ summaries: DailySummary[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/summaries`);
  }

  /**
   * One Research Analyst's notes files.
   * @param researchAnalystName The Research Analyst.
   * @returns The notes, newest first.
   */
  notes(researchAnalystName: string): Promise<{ notes: NotesFile[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/notes`);
  }

  /**
   * Searches a Research Analyst's past sessions, summaries, journal and notes.
   * @param researchAnalystName The Research Analyst.
   * @param keywords The words to look for.
   * @returns The hits, and whether they hold every word.
   */
  search(researchAnalystName: string, keywords: string): Promise<{ matched_every_word: boolean; hits: SearchHit[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/search?keywords=${encodeURIComponent(keywords)}&limit=40`);
  }

  /**
   * The files the user may edit.
   * @returns The files.
   */
  files(): Promise<{ files: EditableFile[] }> {
    return this.request('GET', '/api/files');
  }

  /**
   * One file's text.
   * @param name The file's name.
   * @param research_analyst Its Research Analyst, or null for a shared file.
   * @returns The text.
   */
  fileText(name: string, research_analyst: string | null): Promise<{ name: string; research_analyst: string | null; text: string }> {
    const researchAnalystPart = research_analyst === null ? '' : `&research_analyst=${encodeURIComponent(research_analyst)}`;
    return this.request('GET', `/api/files/content?name=${encodeURIComponent(name)}${researchAnalystPart}`);
  }

  /**
   * Saves one file.
   * @param name The file's name.
   * @param research_analyst Its Research Analyst, or null for a shared file.
   * @param text The new text.
   * @returns The saved size.
   */
  saveFile(name: string, research_analyst: string | null, text: string): Promise<{ characters: number }> {
    return this.request('PUT', '/api/files/content', {
      name,
      research_analyst,
      text,
    });
  }

  /**
   * Every proposal, with its difference.
   * @returns The proposals, newest first.
   */
  proposals(): Promise<{ proposals: Proposal[] }> {
    return this.request('GET', '/api/proposals');
  }

  /**
   * Accepts or rejects a proposal.
   * @param proposalId The proposal.
   * @param accept True to accept, false to reject.
   * @returns The gateway's confirmation.
   */
  decideProposal(proposalId: string, accept: boolean): Promise<Record<string, unknown>> {
    return this.request('POST', `/api/proposals/${proposalId}/${accept ? 'accept' : 'reject'}`);
  }

  /**
   * One Research Analyst's jobs and recent runs.
   * @param researchAnalystName The Research Analyst.
   * @returns The jobs and runs.
   */
  jobs(researchAnalystName: string): Promise<{ jobs: CronJob[]; recent_runs: CronRun[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/jobs`);
  }

  /**
   * Creates a job.
   * @param researchAnalystName The Research Analyst.
   * @param job The job.
   * @returns The job with its next runs.
   */
  createJob(researchAnalystName: string, job: NewJob): Promise<CronJob> {
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/jobs`, job);
  }

  /**
   * Deletes a job.
   * @param researchAnalystName The Research Analyst.
   * @param jobId The job.
   * @returns The deleted job's description.
   */
  deleteJob(researchAnalystName: string, jobId: string): Promise<{ deleted: string }> {
    return this.request('DELETE', `/api/research-analysts/${researchAnalystName}/jobs/${jobId}`);
  }

  /**
   * Starts a job now.
   * @param researchAnalystName The Research Analyst.
   * @param jobId The job.
   * @returns A confirmation.
   */
  runJob(researchAnalystName: string, jobId: string): Promise<{ started: string }> {
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/jobs/${jobId}/run`);
  }

  /**
   * One Research Analyst's skills.
   * @param researchAnalystName The Research Analyst.
   * @returns The usable and hidden skills.
   */
  skills(researchAnalystName: string): Promise<{ available: SkillEntry[]; hidden: HiddenSkillEntry[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/skills`);
  }

  /**
   * The subagent definitions.
   * @returns The subagents and the files that could not be read.
   */
  subagents(): Promise<{ subagents: SubagentEntry[]; broken: { path: string; error: string }[] }> {
    return this.request('GET', '/api/subagents');
  }

  /**
   * The MCP servers.
   * @returns Each server's state.
   */
  mcpServers(): Promise<{ servers: McpServerEntry[] }> {
    return this.request('GET', '/api/mcp');
  }

  /**
   * The installed packages.
   * @returns The packages.
   */
  packages(): Promise<{ packages: PackageEntry[] }> {
    return this.request('GET', '/api/packages');
  }

  /**
   * One Research Analyst's checkpoints.
   * @param researchAnalystName The Research Analyst.
   * @returns The checkpoints, newest first.
   */
  checkpoints(researchAnalystName: string): Promise<{ checkpoints: CheckpointEntry[] }> {
    return this.request('GET', `/api/research-analysts/${researchAnalystName}/checkpoints`);
  }

  /**
   * Restores a Research Analyst's files from a checkpoint.
   * @param researchAnalystName The Research Analyst.
   * @param checkpointId The checkpoint.
   * @returns The restored checkpoint and the one that undoes the restore.
   */
  restoreCheckpoint(researchAnalystName: string, checkpointId: string): Promise<{ restored: string; undo_checkpoint_id: string }> {
    return this.request('POST', `/api/research-analysts/${researchAnalystName}/checkpoints/${checkpointId}/restore`);
  }

  /**
   * Today's model usage.
   * @returns Usage per Research Analyst and backend, and rate-limit reports.
   */
  usage(): Promise<UsageDocument> {
    return this.request('GET', '/api/usage');
  }

  /**
   * The packages' web apps.
   * @returns Each app and its state.
   */
  async apps(): Promise<AppEntry[]> {
    const document = await this.request<{ apps: AppEntry[] }>('GET', '/api/apps');
    return document.apps;
  }

  /**
   * Starts, stops or restarts an app's systemd unit.
   * @param packageName The package.
   * @param action "start", "stop" or "restart".
   * @returns The app and its state afterwards.
   */
  appAction(packageName: string, action: 'start' | 'stop' | 'restart'): Promise<AppEntry> {
    return this.request('POST', `/api/apps/${encodeURIComponent(packageName)}/${action}`);
  }

  /**
   * Telegram's state, paired chats and waiting codes.
   * @returns The Telegram status.
   */
  async telegram(): Promise<TelegramStatus> {
    const document = await this.request<{ telegram: TelegramStatus }>('GET', '/api/channels');
    return document.telegram;
  }

  /**
   * Pairs the Telegram chat that was given a code.
   * @param code The code the bot sent.
   * @returns The paired chat.
   */
  approvePairing(code: string): Promise<Record<string, unknown>> {
    return this.request('POST', `/api/channels/telegram/pairings/${encodeURIComponent(code)}/approve`);
  }

  /**
   * Unpairs a Telegram chat.
   * @param chatId The chat.
   * @returns The removed chat.
   */
  revokePairing(chatId: number): Promise<Record<string, unknown>> {
    return this.request('DELETE', `/api/channels/telegram/chats/${chatId}`);
  }

  /**
   * Whether push notifications are on, and the phones that receive them.
   * @returns The phones, without their Firebase tokens.
   */
  devices(): Promise<DevicesDocument> {
    return this.request('GET', '/api/devices');
  }

  /**
   * Registers this phone for push notifications.
   * @param token The phone's Firebase Cloud Messaging token.
   * @param name The phone's name.
   * @returns The registered phone.
   */
  registerDevice(token: string, name: string): Promise<PhoneDevice> {
    return this.request('POST', '/api/devices', {
      token,
      name,
    });
  }

  /**
   * Removes a phone, so it gets no more notifications.
   * @param deviceId The phone's id.
   * @returns The removed phone.
   */
  removeDevice(deviceId: string): Promise<PhoneDevice> {
    return this.request('DELETE', `/api/devices/${encodeURIComponent(deviceId)}`);
  }

  /**
   * Sends a test notification to one phone.
   * @param deviceId The phone's id.
   * @returns Whether Firebase accepted it.
   */
  testDevice(deviceId: string): Promise<{ sent: boolean }> {
    return this.request('POST', `/api/devices/${encodeURIComponent(deviceId)}/test`);
  }

  /**
   * The configuration, with secrets masked.
   * @returns research_agent.toml as the gateway read it.
   */
  configuration(): Promise<Record<string, unknown>> {
    return this.request('GET', '/api/configuration');
  }

  /**
   * Sends one request with the token and reads its JSON answer.
   * @param method The HTTP method.
   * @param path The address under the gateway.
   * @param body The JSON body, if any.
   * @returns The answer.
   * @throws ApiError when the gateway answers with an error.
   */
  private async request<Answer>(method: string, path: string, body?: unknown): Promise<Answer> {
    const headers: Record<string, string> = {
      Authorization: `Bearer ${tokenStore.current() ?? ''}`,
    };
    let encoded: BodyInit | undefined;
    if (body instanceof FormData) {
      encoded = body;
    } else if (body !== undefined) {
      headers['Content-Type'] = 'application/json';
      encoded = JSON.stringify(body);
    }
    const response = await fetch(gatewayAddress.url(path), {
      method,
      headers,
      body: encoded,
    });
    if (response.status === 401) {
      tokenStore.clear();
    }
    if (!response.ok) {
      throw new ApiError(response.status, await this.explain(response));
    }
    return (await response.json()) as Answer;
  }

  /**
   * Reads the explanation from an error answer.
   * @param response The error answer.
   * @returns FastAPI's detail text, or the status text.
   */
  private async explain(response: Response): Promise<string> {
    try {
      const body = await response.json();
      if (typeof body.detail === 'string') {
        return body.detail;
      }
      return JSON.stringify(body.detail);
    } catch {
      return response.statusText;
    }
  }
}

export const apiClient = new ApiClient();
