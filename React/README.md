# Release SEO owner console

Screens:

- Today — one article waiting for review, and the demo-form check
- Articles — revision list
- Article review — claims beside sources, mobile preview, Save draft kept apart from Publish
- Site checks — healthy, urgent and recovery
- Results — visits, demos and qualified demos, shown as separate counts
- Operations — service boundary, trace and committed outbox events
- Settings — plan, pause, owner or editor, reset

Rules mirrored from the Python services:

- An editor cannot approve or publish.
- Approving records the content hash. Editing the closing paragraph drops it.
- Schedule only follows an approval of the current hash.
- Publish asks for confirmation, then records one write per revision.
- Retiring "split allocation" blocks dependent text.
- Pause refuses the write.
- A live page is not marked indexed.

Data on screen is a fictional steel-billing tenant, Meridian Ledger.
