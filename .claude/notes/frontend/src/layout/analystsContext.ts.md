# analystsContext.ts

The running analysts' state, polled once by the layout and shared with every page so they agree.

`refresh` returns a promise since 2026-10-18, matching `usePolled`, so a page can wait for the list to include an analyst it just created or restored.
