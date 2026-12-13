# Phase 02 visual evidence

Actual built React UI served by local FastAPI, backed by disposable loopback TLS PostgreSQL. All customers, replies, issues and internal notes are fictional. Model credentials are disabled. Screenshots show actual saved local state, not a mock operational dashboard. Browser clock/session expiry is real; policy decisions retain the explicit November 28, 2026 fixture date.

| Screenshot | Caption |
| --- | --- |
| [Customer case](browser/customer-case-1440-light.png) | 1440 px: a saved queued case, public tracking and explicit entry into the session's fictional agent role. |
| [Customer resolution](browser/customer-resolution.png) | Public resolution, bounded status history, helpfulness feedback and reopening controls. No internal note is included. |
| [Desktop inbox, light](browser/agent-1440-light.png) | Three-column filtered queue, conversation with labeled simulated human reply, structured handoff/context and separate internal notes below the context scroll. AI reply authority is paused. |
| [Desktop inbox, dark](browser/agent-1440-dark.png) | The same canonical case with semantic dark tokens; data and controls are unchanged by appearance. |
| [1024 conversation](browser/agent-1024-light.png) | Stacked panel navigation preserves message view and human reply composer. |
| [1024 context](browser/agent-1024-context.png) | Context/evidence/notes are reachable through the Context panel. |
| [768 conversation](browser/agent-768-light.png) | Tablet layout retains reply ownership, history, resolve/return controls and editable suggestion. |
| [768 context](browser/agent-768-context.png) | Tablet context uses its own scroll area; long issue text wraps. |
| [375 conversation](browser/agent-375-light.png) | Mobile composer and state controls remain usable with no document horizontal overflow; transcript scrolls independently. |
| [375 context](browser/agent-375-context.png) | Mobile customer context and structured handoff, with notes below in the same scroll area; no forced three-column squeeze. |

Before: [Phase 01 customer UI](../../phase-01.md#before-and-after-screenshots) and [original audit captures](../../phase-00.md#screenshots) are preserved. There was no functioning agent UI before this phase, so no fabricated before-inbox image is supplied.

The browser report records the assertions behind these captures. Manual review inspected desktop light/dark and 375 conversation/context images. These screenshots establish appearance and observed local state, not independent research performance, acoustic quality or production capacity.
