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
  AnalystRecord,
  AnalystRecordsDocument,
  AnalystSummary,
  AnalystsDocument,
  DevicesDocument,
  EditableFile,
  Exchange,
  HiddenSkillEntry,
  JournalDocument,
  McpServerEntry,
  NewAnalyst,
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
   * Checks a token by asking for the analysts with it.
   * @param token The token to check.
   * @param address The gateway to ask, or the saved one when left out.
   * @returns True when the gateway accepts it.
   */
  async isAccepted(token: string, address?: string): Promise<boolean> {
    const response = await fetch(gatewayAddress.url('/api/analysts', address), {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });
    return response.ok;
  }

  /**
   * Every analyst's state.
   * @returns The analysts.
   */
  analysts(): Promise<AnalystsDocument> {
    return this.request<AnalystsDocument>('GET', '/api/analysts');
  }

  /**
   * Every analyst's record, retired ones included.
   * @returns The records, oldest first, each with whether the analyst is running now.
   */
  analystRecords(): Promise<AnalystRecordsDocument> {
    return this.request<AnalystRecordsDocument>('GET', '/api/analyst-records');
  }

  /**
   * The ten project stages and every project analyst's stage, history and waiting gate card.
   * @returns The stages and the projects, oldest first.
   */
  projects(): Promise<ProjectsDocument> {
    return this.request<ProjectsDocument>('GET', '/api/projects');
  }

  /**
   * Puts an analyst's project in any stage, forwards or back.
   * @param analystName The analyst.
   * @param stage The stage's short name, such as "data".
   * @param reason Why, which the stage history keeps.
   * @returns The project afterwards.
   * @throws ApiError when there is no such analyst or stage.
   */
  setProjectStage(analystName: string, stage: string, reason: string): Promise<ProjectSummary> {
    return this.request<ProjectSummary>('POST', `/api/projects/${analystName}/stage`, {
      stage,
      reason,
    });
  }

  /**
   * Creates an analyst and starts it.
   * @param analyst The new analyst's name, project, source and instructions.
   * @returns Its record.
   * @throws ApiError with the gateway's reason when the name is invalid or taken or the project is empty.
   */
  createAnalyst(analyst: NewAnalyst): Promise<AnalystRecord> {
    return this.request<AnalystRecord>('POST', '/api/analysts', analyst);
  }

  /**
   * Stops an analyst and marks it retired; its files, memory and study stay.
   * @param analystName The analyst.
   * @returns Its record, now retired.
   * @throws ApiError when it is not running or is the last running analyst.
   */
  retireAnalyst(analystName: string): Promise<AnalystRecord> {
    return this.request<AnalystRecord>('POST', `/api/analysts/${analystName}/retire`);
  }

  /**
   * Brings a retired analyst back with its memory and sessions.
   * @param analystName The analyst.
   * @returns Its record.
   * @throws ApiError when there is no such retired analyst.
   */
  restoreAnalyst(analystName: string): Promise<AnalystRecord> {
    return this.request<AnalystRecord>('POST', `/api/analysts/${analystName}/restore`);
  }

  /**
   * The analysts' questions, plans and permission requests.
   * @param status "pending" for those waiting, or "all".
   * @returns The requests, oldest first.
   */
  async requests(status: 'pending' | 'all' = 'pending'): Promise<UserRequest[]> {
    const document = await this.request<{ requests: UserRequest[] }>('GET', `/api/requests?status=${status}`);
    return document.requests;
  }

  /**
   * Answers an analyst's questions.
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
   * Approves an analyst's plan, or asks for changes.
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
   * Makes an analyst ask again before using a tool.
   * @param analyst The analyst.
   * @param toolName The tool.
   * @returns Whether a grant was removed.
   */
  revokePermission(analyst: string, toolName: string): Promise<{ revoked: boolean }> {
    return this.request('POST', '/api/permissions/revoke', {
      analyst,
      tool_name: toolName,
    });
  }

  /**
   * Closes an analyst's request without answering it.
   * @param requestId The request.
   * @returns The dismissed request.
   */
  dismissRequest(requestId: string): Promise<UserRequest> {
    return this.request<UserRequest>('POST', `/api/requests/${requestId}/dismiss`);
  }

  /**
   * Tries one backend first from now on, optionally with another of its provider's models, or returns to the configured order.
   * @param analystName The analyst.
   * @param backendName The backend, or null for the configured order.
   * @param model Another model the backend offers, or null for its configured one.
   * @returns The analyst's state afterwards.
   */
  chooseModel(analystName: string, backendName: string | null, model: string | null = null): Promise<AnalystSummary> {
    return this.request<AnalystSummary>('POST', `/api/analysts/${analystName}/model`, {
      backend: backendName,
      model,
    });
  }

  /**
   * How full an analyst's context window is, and which tools it has.
   * @param analystName The analyst.
   * @returns The latest snapshot, or null usage before the first turn, and the tool names.
   */
  analystContext(analystName: string): Promise<ContextDocument> {
    return this.request<ContextDocument>('GET', `/api/analysts/${analystName}/context`);
  }

  /**
   * An analyst's slash commands and usable skills, as /help lists them.
   * @param analystName The analyst.
   * @returns The analyst and its command entries.
   */
  analystCommands(analystName: string): Promise<CommandsDocument> {
    return this.request<CommandsDocument>('GET', `/api/analysts/${analystName}/commands`);
  }

  /**
   * Sends a message or slash command to an analyst, with files uploaded beforehand.
   * @param analystName The analyst.
   * @param text The message; may be empty when files are attached.
   * @param attachmentIds The uploads to send with it.
   * @returns The new trigger's id.
   */
  sendMessage(analystName: string, text: string, attachmentIds: string[] = []): Promise<{ trigger_id: string }> {
    return this.request('POST', `/api/analysts/${analystName}/messages`, {
      text,
      attachment_ids: attachmentIds,
    });
  }

  /**
   * Uploads one file for an analyst, to send with a message.
   * @param analystName The analyst.
   * @param file The file.
   * @returns The stored attachment.
   */
  uploadAttachment(analystName: string, file: File): Promise<Attachment> {
    const form = new FormData();
    form.append('file', file, file.name);
    return this.request('POST', `/api/analysts/${analystName}/attachments`, form);
  }

  /**
   * Fetches an uploaded file, to show a picture or open a document.
   * @param analystName The analyst.
   * @param attachmentId The upload.
   * @returns The file's contents.
   */
  async attachmentFile(analystName: string, attachmentId: string): Promise<Blob> {
    const response = await fetch(gatewayAddress.url(`/api/analysts/${analystName}/attachments/${attachmentId}`), {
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
   * Fetches a picture in an analyst's folder, such as a screenshot shown in a tool's card.
   * @param analystName The analyst.
   * @param picturePath The picture's path relative to the analyst folder.
   * @returns The picture.
   */
  async analystPicture(analystName: string, picturePath: string): Promise<Blob> {
    const encodedPath = picturePath.split('/').map(encodeURIComponent).join('/');
    const response = await fetch(gatewayAddress.url(`/api/analysts/${analystName}/pictures/${encodedPath}`), {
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
   * Pauses an analyst.
   * @param analystName The analyst.
   * @returns The analyst's new state.
   */
  pause(analystName: string): Promise<AnalystSummary> {
    return this.request('POST', `/api/analysts/${analystName}/pause`);
  }

  /**
   * Resumes an analyst.
   * @param analystName The analyst.
   * @returns The analyst's new state.
   */
  resume(analystName: string): Promise<AnalystSummary> {
    return this.request('POST', `/api/analysts/${analystName}/resume`);
  }

  /**
   * One analyst's journal for a day.
   * @param analystName The analyst.
   * @param limit The most events.
   * @returns The day's events, oldest first.
   */
  analystJournal(analystName: string, limit: number): Promise<JournalDocument> {
    return this.request('GET', `/api/analysts/${analystName}/journal?limit=${limit}`);
  }

  /**
   * Every analyst's journal for today, merged, plus the gateway's own.
   * @param analystNames The analysts.
   * @param limit The most events per analyst.
   * @returns The events, oldest first.
   */
  async allJournals(analystNames: string[], limit: number): Promise<JournalDocument> {
    const documents = [];
    for (const analystName of analystNames) {
      documents.push(this.analystJournal(analystName, limit));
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
   * One analyst's sessions.
   * @param analystName The analyst.
   * @returns The current session and every session with its size.
   */
  sessions(analystName: string): Promise<{ current: string | null; sessions: SessionEntry[] }> {
    return this.request('GET', `/api/analysts/${analystName}/sessions`);
  }

  /**
   * One session's exchanges.
   * @param analystName The analyst.
   * @param sessionId The session.
   * @returns The exchanges, oldest first.
   */
  session(analystName: string, sessionId: string): Promise<{ session_id: string; exchanges: Exchange[] }> {
    return this.request('GET', `/api/analysts/${analystName}/sessions/${sessionId}`);
  }

  /**
   * One analyst's daily summaries.
   * @param analystName The analyst.
   * @returns The summaries, newest first.
   */
  summaries(analystName: string): Promise<{ summaries: DailySummary[] }> {
    return this.request('GET', `/api/analysts/${analystName}/summaries`);
  }

  /**
   * One analyst's notes files.
   * @param analystName The analyst.
   * @returns The notes, newest first.
   */
  notes(analystName: string): Promise<{ notes: NotesFile[] }> {
    return this.request('GET', `/api/analysts/${analystName}/notes`);
  }

  /**
   * Searches an analyst's past sessions, summaries, journal and notes.
   * @param analystName The analyst.
   * @param keywords The words to look for.
   * @returns The hits, and whether they hold every word.
   */
  search(analystName: string, keywords: string): Promise<{ matched_every_word: boolean; hits: SearchHit[] }> {
    return this.request('GET', `/api/analysts/${analystName}/search?keywords=${encodeURIComponent(keywords)}&limit=40`);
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
   * @param analyst Its analyst, or null for a shared file.
   * @returns The text.
   */
  fileText(name: string, analyst: string | null): Promise<{ name: string; analyst: string | null; text: string }> {
    const analystPart = analyst === null ? '' : `&analyst=${encodeURIComponent(analyst)}`;
    return this.request('GET', `/api/files/content?name=${encodeURIComponent(name)}${analystPart}`);
  }

  /**
   * Saves one file.
   * @param name The file's name.
   * @param analyst Its analyst, or null for a shared file.
   * @param text The new text.
   * @returns The saved size.
   */
  saveFile(name: string, analyst: string | null, text: string): Promise<{ characters: number }> {
    return this.request('PUT', '/api/files/content', {
      name,
      analyst,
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
   * One analyst's jobs and recent runs.
   * @param analystName The analyst.
   * @returns The jobs and runs.
   */
  jobs(analystName: string): Promise<{ jobs: CronJob[]; recent_runs: CronRun[] }> {
    return this.request('GET', `/api/analysts/${analystName}/jobs`);
  }

  /**
   * Creates a job.
   * @param analystName The analyst.
   * @param job The job.
   * @returns The job with its next runs.
   */
  createJob(analystName: string, job: NewJob): Promise<CronJob> {
    return this.request('POST', `/api/analysts/${analystName}/jobs`, job);
  }

  /**
   * Deletes a job.
   * @param analystName The analyst.
   * @param jobId The job.
   * @returns The deleted job's description.
   */
  deleteJob(analystName: string, jobId: string): Promise<{ deleted: string }> {
    return this.request('DELETE', `/api/analysts/${analystName}/jobs/${jobId}`);
  }

  /**
   * Starts a job now.
   * @param analystName The analyst.
   * @param jobId The job.
   * @returns A confirmation.
   */
  runJob(analystName: string, jobId: string): Promise<{ started: string }> {
    return this.request('POST', `/api/analysts/${analystName}/jobs/${jobId}/run`);
  }

  /**
   * One analyst's skills.
   * @param analystName The analyst.
   * @returns The usable and hidden skills.
   */
  skills(analystName: string): Promise<{ available: SkillEntry[]; hidden: HiddenSkillEntry[] }> {
    return this.request('GET', `/api/analysts/${analystName}/skills`);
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
   * One analyst's checkpoints.
   * @param analystName The analyst.
   * @returns The checkpoints, newest first.
   */
  checkpoints(analystName: string): Promise<{ checkpoints: CheckpointEntry[] }> {
    return this.request('GET', `/api/analysts/${analystName}/checkpoints`);
  }

  /**
   * Restores an analyst's files from a checkpoint.
   * @param analystName The analyst.
   * @param checkpointId The checkpoint.
   * @returns The restored checkpoint and the one that undoes the restore.
   */
  restoreCheckpoint(analystName: string, checkpointId: string): Promise<{ restored: string; undo_checkpoint_id: string }> {
    return this.request('POST', `/api/analysts/${analystName}/checkpoints/${checkpointId}/restore`);
  }

  /**
   * Today's model usage.
   * @returns Usage per analyst and backend, and rate-limit reports.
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
