# apiClient.ts

One method per API route the pages use. Errors become `ApiError` with FastAPI's `detail` text, so pages can show the gateway's own explanation, such as the reason a file could not be saved.

`allJournals` reads every Research Analyst's journal and the gateway's own, then sorts the events by time, because the API has one journal per Research Analyst. The Activity page uses it to show the whole day on first load.

## Attachments, since 2026-10-17

`uploadAttachment` sends a `FormData` body; `request` leaves the `Content-Type` header unset for it, so the browser writes the multipart boundary itself. `attachmentFile` fetches a stored file with the token, for pictures and documents shown through `blob:` addresses. `sendMessage` takes the attachment identifiers.

`research_analystPicture` encodes each part of the path separately, so the slashes between folders stay as they are while spaces and other characters in file names are escaped.

## Research Analyst roster, since 2026-10-18

`research_analystRecords`, `createResearchAnalyst`, `retireResearchAnalyst` and `restoreResearchAnalyst` call the roster routes. The records have their own address, `/api/research-analyst-records`, because `/api/research-analysts/records` would be read as a Research Analyst named "records". When the gateway refuses a request, `ApiError` carries its `detail` text, such as "A Research Analyst named 'general' already exists", which the Research Analysts page shows as it is.
