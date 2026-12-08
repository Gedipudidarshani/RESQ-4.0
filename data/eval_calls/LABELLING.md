# Labelling guide and provenance

**Provenance.** The 58 calls in `calls.jsonl` were written and labelled by an AI coding assistant (Claude Code) in one
session. They are synthetic. **They have not been reviewed by the repository owner, by a native Tamil speaker, or by an
emergency call-taker.** Treat labels as a first draft until `[FILL: reviewer name, date]` signs them off.

## Fields
| Field | Definition |
|---|---|
| `category` | One of the eight incident categories. Non-emergencies, tests and unclassifiable calls are `Other Emergency`. |
| `casualty_reported` | `true` iff the caller says someone **is injured, hurt, bleeding, unconscious or acutely ill**. Being trapped or at risk is *not* a casualty. |
| `affected_count` | Number of people the caller says are injured, ill, trapped or in danger; `null` if not stated or only vague ("many"). |
| `caller_is_remote` | `true` iff the caller says they are **not at the scene** (office, home, relaying someone else's call). Being across the street is not remote. |

## Splits
`dev` (24): for designing prompts/validators. `test` (34): held out; do not tune against it. If you change prompts or code
after looking at test errors, **add new test calls** rather than re-using these.

## Tags
`negation`, `remote`, `relayed`, `colloquial` (spoken Tamil), `formal` (written Tamil), `tanglish` (Tamil in Latin letters),
`noisy`, `non-emergency`. Some calls are genuinely ambiguous; a second annotator would likely disagree on a few.
