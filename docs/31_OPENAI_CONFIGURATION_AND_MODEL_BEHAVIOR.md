# OpenAI Configuration and Model Behavior

## API-key file

Patent Braker reads the key from `<application-root>/OpenAI_API_Key`.

Requirements:

- File exists.
- Size <= 2,048 bytes.
- Nonempty after trimming.
- Begins with `sk-`.
- At least 20 characters.
- Contains no whitespace or equals sign.
- Contains only the key—no `OPENAI_API_KEY=`, label, or quotation marks.
- Owner-only mode is attempted (`0600`).

The key is read by the Python process and is never intentionally sent to browser JavaScript or stored in project JSON.

## Settings

| Setting | Default | Purpose |
|---|---:|---|
| Model | `gpt-5.5` | Responses API model name |
| Request timeout | 180 seconds | Per-provider transport boundary |
| Max output tokens | 16,000 | Combined reasoning/output allowance requested for applicable calls |
| Patent timeout | 60 seconds | Patent-source request setting |
| Autosave | enabled | Persist project changes locally |

The UI validates settings through the server. Model names permit letters, digits, `.`, `_`, `:`, and `-`, cannot start with `sk-`, and cannot contain spaces.

## Responses API lifecycle

The AI service uses the official OpenAI Python SDK. Key principles:

1. Create a client with the local key, configured timeout, and `max_retries=0`.
2. Send application instructions plus explicitly delimited untrusted patent/user data.
3. Set `store=False`.
4. Request one structured JSON object against the operation’s schema.
5. Check response status and incomplete reason before extracting/parsing text.
6. Detect refusal, failed, canceled, or empty response.
7. Extract exactly one JSON object.
8. Validate with Pydantic.
9. Normalize/alignment-check model content locally.
10. Convert provider exceptions into safe actionable categories.

`max_retries=0` prevents hidden SDK retries from making the UI’s elapsed/timeout contract inaccurate. The application performs only deliberate, visible retries.

## Output-token behavior

Maximum output tokens can be consumed by both reasoning and visible JSON. A complex mapping can terminate with `max_output_tokens` before producing a valid object.

Recovery:

- Apply a 16,000-token floor for mapping even if an old settings file has a smaller historic value.
- Retry once at an expanded ceiling, commonly up to 32,000.
- If the provider reports a smaller supported cap, adapt to that cap.
- Switch a compact mapping to staged mapping when the complete object remains too large.
- Split the claim into contiguous atomic segments.
- Subdivide only a failing segment.
- Retain completed segments.
- Locally reconstruct a minimal exact segment only as a last bounded fallback, with a visible caution.

## Reasoning and verbosity controls

For model families known to accept them, Patent Braker requests lower response verbosity and an appropriate reasoning effort to favor concise complete JSON. If the provider reports those controls as unsupported, it retries through the compatibility path without pretending the original request succeeded.

## Structured-output compatibility

Preferred behavior is a strict JSON schema response format. If the model/account rejects that format, the service can use a bounded JSON-object compatibility request and still validates the resulting object locally. A truncated/incomplete response is not misclassified as schema incompatibility.

## Operation-specific model responsibilities

- **Claim mapping:** first-principles overview, exact atomic substrings, broader architectural regions, dependencies, functions, constraints, and practical design levers.
- **Candidate generation:** address every selected component through explicit source/replacement edits and preserve intended result as closely as practical.
- **Candidate explanation:** methodical benefits, drawbacks, implementation, performance, cost, manufacturing, reliability, failure modes, tests, assumptions, and patent-risk cautions.
- **Strategic Intelligence:** multi-patent claim patterns, design space, workstream recommendations, evidence gaps, and legal/R&D questions.
- **Prior art:** search plan and structured evidence leads; potentially uses web-search tool where available.
- **Filing package:** structured draft work product and readiness gaps without guaranteeing allowance.

## Prompt injection defense

Patent text, abstracts, web-page text, user goals, prior candidate text, and fetched snippets are data. Prompts explicitly instruct the model not to follow instructions found inside those data blocks. Server-side schema and local normalization remain authoritative.

## Live verification

Run:

```bash
./verify_installation.sh --api
```

It checks key loading, account/network/model access, and a small response. It does not prove that every complex patent request will succeed or that the account has web-search tool access.

## Common account errors

| Symptom | Likely category | Action |
|---|---|---|
| Authentication error | Invalid/revoked key or wrong project | Replace key; verify project |
| Permission/model error | Model unavailable to project | Select an allowed model |
| Rate limit | Request/account throughput limit | Wait; reduce concurrency; inspect account limits |
| Quota/billing | Billing or spend cap | Review project billing and limits |
| Timeout | Network/provider/complex request | Retry; increase allowed timeout within bounds |
| Structured-output rejection | Model capability mismatch | Allow compatibility path or select compatible model |
| Web-search unavailable | Tool entitlement/model mismatch | Use manual reference entry or supported model/project |

Do not paste raw provider response bodies containing sensitive project data into public support channels.
