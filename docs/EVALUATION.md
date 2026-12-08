# Evaluation

## What is measured, and on what

**Data.** `data/eval_calls/calls.jsonl`: 58 short call transcripts (English, Tamil, Tanglish). They were **written and
labelled by an AI coding assistant (Claude Code) in a single session**, not by emergency call-takers, and **the repository
owner has not reviewed or adjudicated the labels**. They are **synthetic**, not recordings of real emergencies, and the
Tamil/Tanglish has not been checked by a native speaker (**pending**). 24 are the *dev* split; **34 are the held-out *test*
split**. The same assistant saw the rule-based baseline's errors on the test split; no LLM prompt has been run against it, and
the baseline code was not changed after seeing them. Label definitions: `data/eval_calls/LABELLING.md`.

**Metrics.** Per-field accuracy with 95% Wilson score intervals (correct at small n: 30/30 is not "100% +/- 0").
Everything is produced by `python scripts/evaluate.py --extractor <keyword|llm> --split test` into `results/`.

## Baseline: the original rule-based voice agent (frozen, unmodified code)

Test split, n = 34 (`results/eval_keyword_test.json`):

| Field | Correct | Accuracy | 95% Wilson CI |
|---|---|---|---|
| Incident category | 16/34 | 47% | 31% to 63% |
| Casualty reported | 23/34 | 68% | 51% to 81% |
| Affected count (exact) | 16/34 | 47% | 31% to 63% |
| Caller is remote | 31/34 | 91% | 77% to 97% |
| **Every field correct** | **3/34** | **9%** | **3% to 23%** |

By language (correct/total):

| Language | Category | Casualty | Count | Remote |
|---|---|---|---|---|
| en | 9/17 | 12/17 | 10/17 | 16/17 |
| ta | 4/9 | 7/9 | 3/9 | 8/9 |
| ta-en | 3/8 | 4/8 | 3/8 | 7/8 |

**The most important finding:** of the 18 wrong categories, **18 are "filed as Road Accident"**. The agent returns
Road Accident for any call it does not recognise, so flood, criminal, medical, structural and industrial calls get routed
as road accidents. Colloquial Tamil ("மூணு", "ரெண்டு") and Tanglish ("rendu per ku kaayam") are largely not matched.
These defects are deliberately **not fixed in the same change that introduced the benchmark**, so the baseline stays a fair
reference and cannot be tuned against the test split.

## The LLM extractor: built, guarded, and NOT yet measured

`RESQ_EXTRACTOR=llm` routes intake through `backend/extraction/`: a model proposes JSON; a deterministic validator
decides what is believed (see below); anything that fails falls back to the rule-based agent and flags a human.

| Result | Status |
|---|---|
| LLM extractor accuracy on the test split | **NOT MEASURED.** Needs a real API key: `ANTHROPIC_API_KEY=... python scripts/evaluate.py --extractor llm --split test`. The script refuses to run without one and `tests/test_eval_harness.py` fails if an LLM result file is committed without that command. |
| Guard behaviour against a hostile/hallucinating model | **Tested** with a scripted stand-in model (`tests/test_extraction_pipeline.py`, `tests/test_extraction_validator.py`). These show the guards work; they do not predict real-model accuracy. |

### What the validator enforces (all unit-tested)
* Output must be one JSON object matching a strict schema; **unknown keys (e.g. `dispatch`, `latitude`) invalidate everything**.
* Every positive claim needs a **verbatim quote that exists in the transcript** (Unicode/case/punctuation-normalised; Tamil
  combining marks preserved). Ungrounded claims are dropped.
* A count must be supported by a number (digit or English/Tamil/Tanglish number word) inside its own quote.
* A non-"Other" category needs a grounded quote, else it is downgraded to "Other Emergency".
* Locations must appear in the transcript; **no coordinates are ever produced**, always `UNCERTAIN`.
* The model has no channel to create actions, change state, or set urgency; phone numbers/e-mails are redacted before the call.

## Speech recognition (Whisper via faster-whisper)

`POST /api/incidents/{id}/audio` transcribes and then runs the same extraction. `results/asr_smoke.json`: model
`tiny`, **n = 3 clean synthetic English sentences** (Windows SAPI voices), mean WER **0.017**,
categories 3/3 correct. This proves the pipeline runs end to end. **It is not evidence for
Tamil, Tanglish, accented, noisy or telephone-band speech, which is untested.** Transcripts are drafts a human confirms.

## Known limits
* AI-written synthetic calls under-represent real distress speech, disfluency, overlapping speakers and ASR errors.
* One annotator (the same AI assistant that wrote the calls): no inter-annotator agreement, and the writer is not independent of the labeller. Some calls are genuinely ambiguous (tagged in the file).
* n = 34 gives wide intervals; differences of a few calls are noise.
