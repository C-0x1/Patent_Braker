# Release Packaging Checklist

## Version/source freeze
- [ ] Name/folder/version consistent everywhere.
- [ ] Default model/pins reviewed.
- [ ] Changes reviewed and release notes complete.

## Secrets/customer data
- [ ] Empty key placeholder mode 0600.
- [ ] No saved projects/settings/runtime/logs/exports.
- [ ] No actual-looking keys or confidential fixtures.

## Clean tree
- [ ] No `.git`, `.venv`, bytecode/cache, build/dist/egg-info, temp files.
- [ ] No links/devices/FIFOs.
- [ ] Scripts executable and ordinary files correct mode.

## Static
- [ ] Python compile, Bash syntax, JS syntax, TOML/SVG parse.
- [ ] Exact requirements/metadata.
- [ ] Wheel builds and includes assets.
- [ ] No unsafe JS sinks or Qt/GPU remnants.

## Tests
- [ ] Unit, integration, provider mocks, parser, mixed plans, idempotency, history, assembly, strategy, prior art, filing, persistence, cleanup, security, exports.

## Visual
- [ ] 280–1440 widths, 125–200% scaling.
- [ ] All home/project/candidate/settings/cleanup flows.
- [ ] Keyboard/focus.
- [ ] No overflow/clipping.
- [ ] Manual screenshot review.

## Manifest/archives
- [ ] Internal manifest generated/verified.
- [ ] ZIP/TAR one top-level folder.
- [ ] CRC/list/path safety.
- [ ] Independent extraction.

## Triple-tree
- [ ] Rerun gates in canonical, ZIP extraction, TAR extraction.
- [ ] Compare entries, bytes, modes.
- [ ] Key/scripts verified in each.

## Publication
- [ ] External hashes, attestation, validation, docs, documentation bundle.
- [ ] Download links tested.
- [ ] External boundary statement and target `--all` required.
