# Project File Format and Examples

## Storage

Project files are owner-local JSON documents in the XDG data `Patent_Braker/sessions` directory. Filenames are generated/sanitized by the application. Users should not edit them while the service is running.

## Public versus persisted shape

- **Public case:** browser/API representation, appropriate process status and UI data, with private/transient fields filtered.
- **Persisted case:** durable owner-local state with schema/version fields and no active process-only job identifiers.

Exact complete examples:

- `reference/demo_project_public.json`
- `reference/demo_project_persisted.json`

## Principal object graph

```text
Case
├── patent metadata and reconstructed claims
├── selected claim and analysis
├── legacy proposals/explanations (compatibility)
├── workstreams
│   └── candidate IDs / active process state (transient as applicable)
├── candidates
├── assemblies
├── strategic reports
├── prior-art reports
├── filing package versions
├── activity events
└── timestamps/schema metadata
```

## Persistence invariants

- File size <= 32 MB.
- JSON top-level and expected nested types are validated/allowlisted.
- Source URLs are revalidated/filter-safe.
- Unknown/malformed legacy content is bounded rather than executed.
- Candidate and filing histories are not overwritten by new generations.
- Active job IDs are cleared/omitted on disk and reconstructed only in process.
- Autosave uses atomic replacement.

## Backup/restore

Use the procedures in `17_BACKUP_MIGRATION_DATA_RECOVERY.md`. Restore only trusted regular JSON files. Do not copy arbitrary symlinks or special files into the sessions directory.

## Programmatic consumption

Prefer `/api/cases/{id}/export.json` or the SDK to reading internal session JSON directly. Export format is intended for work-product interchange; persisted format is an implementation detail that can migrate between releases.
