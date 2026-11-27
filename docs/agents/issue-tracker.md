# Issue tracker: local markdown

Specs and tickets live as markdown files under `docs/spec/`.

- One directory per feature: `docs/spec/<feature-slug>/`
- The spec is `docs/spec/<feature-slug>/spec.md`
- Tickets are one file each: `docs/spec/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01` in dependency order
- Each ticket has a `Status:` line near the top, using a label from `triage-labels.md`
- Discussion appends to the bottom of a ticket under `## Comments`

To publish, create the file under `docs/spec/<feature-slug>/`. To fetch a ticket, read the file at the path or number given.
