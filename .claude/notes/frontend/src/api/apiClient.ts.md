# apiClient.ts

One method per API route the pages use. Errors become `ApiError` with FastAPI's `detail` text, so pages can show the gateway's own explanation, such as the reason a file could not be saved.

`allJournals` reads every analyst's journal and the gateway's own, then sorts the events by time, because the API has one journal per analyst. The Activity page uses it to show the whole day on first load.

## Attachments, since 2026-10-17

`uploadAttachment` sends a `FormData` body; `request` leaves the `Content-Type` header unset for it, so the browser writes the multipart boundary itself. `attachmentFile` fetches a stored file with the token, for pictures and documents shown through `blob:` addresses. `sendMessage` takes the attachment identifiers.

`analystPicture` encodes each part of the path separately, so the slashes between folders stay as they are while spaces and other characters in file names are escaped.

## Analyst roster, since 2026-10-18

`analystRecords`, `createAnalyst`, `retireAnalyst` and `restoreAnalyst` call the roster routes. The records have their own address, `/api/analyst-records`, because `/api/analysts/records` would be read as an analyst named "records". When the gateway refuses a request, `ApiError` carries its `detail` text, such as "An analyst named 'general' already exists", which the Analysts page shows as it is.
