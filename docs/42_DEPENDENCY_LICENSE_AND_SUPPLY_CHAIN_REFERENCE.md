# Dependency, License, and Supply-Chain Reference

## Application license

The source release includes an MIT License. Organizational distribution still requires review of third-party dependency licenses and customer contract obligations.

## Exact runtime pins

- `openai==2.53.0`
- `pydantic==2.13.4`
- `pydantic-core==2.46.4`
- `httpx==0.28.1`
- `httpcore==1.0.9`
- `beautifulsoup4==4.14.3`
- `soupsieve==2.8.4`
- `anyio==4.14.2`
- `annotated-types==0.8.0`
- `certifi==2026.7.22`
- `distro==1.9.0`
- `h11==0.16.0`
- `idna==3.18`
- `jiter==0.16.0`
- `sniffio==1.3.1`
- `tqdm==4.70.0`
- `typing-extensions==4.16.0`
- `typing-inspection==0.4.2`

## Dependency roles

- `openai`, `jiter`, `distro`, `tqdm`: official provider SDK and supporting runtime.
- `pydantic`, `pydantic-core`, `annotated-types`, `typing-inspection`, `typing-extensions`: strict data validation and typing support.
- `httpx`, `httpcore`, `anyio`, `h11`, `sniffio`, `certifi`, `idna`: provider HTTP/TLS/async foundations.
- `beautifulsoup4`, `soupsieve`: bounded patent HTML parsing/selectors.

## Supply-chain controls

- Exact pins reduce accidental drift but do not prove package integrity.
- Use a trusted Python index and TLS.
- Retain package hashes or an organization-controlled lock file/wheelhouse for higher-assurance deployments.
- Scan dependencies for known vulnerabilities before each commercial release.
- Build/test on supported Ubuntu/architectures.
- Do not install the project editable in customer folders.
- Run `pip check` after installation.
- Consider signed release artifacts and provenance attestations.

## License due diligence

Before selling/distributing, produce an authoritative third-party notices file from the exact installed wheels. Verify license classifiers/texts rather than relying only on package names. This documentation does not assert that every transitive legal obligation has been reviewed by counsel.

## Upgrade procedure

1. Create a branch/release candidate.
2. Review upstream changelogs/security advisories.
3. Update pins consistently in requirements and pyproject.
4. Rebuild from a clean environment.
5. Run all deterministic/rendered/archive checks.
6. Re-evaluate API behavior and prompts for OpenAI SDK changes.
7. Regenerate dependency and license inventories.
8. Document compatibility and rollback.
