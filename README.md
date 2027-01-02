# Anviksha · PDF practice pilot

[Architecture and design decisions](docs/08-anviksha-architecture.md) · [Screen flows and student journey](docs/06-prototype-design.md) · [Earlier PRD](docs/05-prototype-prd.md)

## Run the prototype on an Apple Silicon Mac

Use a native arm64 terminal with Git, Xcode command line tools and [uv](https://docs.astral.sh/uv/). If needed, run `xcode-select --install` and install uv with `brew install uv`. The first setup downloads Python 3.12 if needed, dependencies and about 2.3 GB of [Qwen3 4B weights](https://huggingface.co/mlx-community/Qwen3-4B-4bit). No API key or previous experiment folders are required. Windows and Linux are currently unsupported because the PDF reader, OCR, embeddings and local inference use Apple frameworks.

```bash
git clone --branch local-prototype --single-branch https://github.com/NitinSingh123/mains-brainstorm-engine.git
cd mains-brainstorm-engine
./setup-anviksha
./anviksha
```

Open [the practice desk](http://127.0.0.1:8765/). Stop with Ctrl+C. Next time, run just `./anviksha`. Use `./anviksha --port 8766` if the default port is busy. To run the regression suite use `.venv-anviksha/bin/python -m unittest discover -s tests`.

## Five-minute check

1. Under **My notes**, add a PDF you can use for testing. A blank library is expected on a fresh clone. For a quick source check, make a one-page PDF with the sentence “NABARD initiated the SHG Bank Linkage Programme in 1992 with RBI support.” Search for NABARD and open the page.
2. Under **Set up practice**, choose Q5 and **Full answer**. Try “RBI initiated the SHG Bank Linkage Programme in 1992. A bank loan can help a group finance a sewing machine beyond the reach of pooled savings.”
3. Check whether the hint flags the attribution without disclosing the correction. Retry with NABARD in place of RBI. Check the original answer, correction, PDF page and retry explanation. Compare the seven review sections under **Progress**. Model output can vary.
4. Switch profiles to check that the second library and history are empty. You can also practise without notes.

## Configuration and privacy

Run only on localhost. Profiles are for one trusted local user. PDFs, student history and model weights stay under the ignored `students/anviksha/` directory. The Python environment is in `.venv-anviksha/`. The original experiment installation remains a fallback. For custom installations, export `ANVIKSHA_MODEL` with an absolute path to an existing MLX Qwen3 model directory before setup and launch. `ANVIKSHA_PYTHON` can override the runtime interpreter.

Optional remote evaluation requires both `ANVIKSHA_GPT` set to a compatible chat model name and `OPENAI_API_KEY` supplied privately. This sends questions, answers and selected text to OpenAI and may incur charges. Leave both unset for local inference. The remote adapter has not been live-tested.

---

## Earlier demo and research notes

The instructions below apply to the older `run.py` demo. Use the launcher above for the current prototype.

# Mains Brainstorm Engine

A brainstorming coach for UPSC Mains aspirants. It trains points to come to
mind the moment you read a question, through repeated timed practice and
feedback based on what *you* missed.

**Status:** local prototype runs end to end. First topic: GS2 – Federalism / Centre-State Relations.

The current product requirements are in the [Prototype PRD](docs/05-prototype-prd.md). It describes the agreed direction for the next version; the status and run instructions here describe the existing implementation.

The [working prototype design](docs/06-prototype-design.md) develops the screen flows, a worked student journey, and system diagrams. Design proposals and pending decisions are marked for discussion.

## Anviksha research and design

Start with the [entity engine working model](docs/entity-engine/README.md) for the two-topic experiment. It includes a [worked data example](docs/entity-engine/example.json) and a plan for comparing manual and AI extraction. Topic selection is still open.

- [Student onboarding](docs/07-onboarding-discussion.md) covers the seven ways Anviksha can learn about a student's preparation, including practice without notes or quizzes.
- Shareable copies are available for the [first PRD draft](output/pdf/mains-brainstorm-engine-prd-draft-0.1.pdf) and [onboarding discussion](output/pdf/anviksha-onboarding-discussion.pdf).

## Run it (needs Python 3.10+ and `pip install pyyaml`)

```
python run.py                              # demo mode: no key, no cost, keyword matching
ANTHROPIC_API_KEY=sk-ant-... python run.py # live mode: real evaluation
```

Then open http://127.0.0.1:8000. Tests: `python -m unittest discover -s tests`.

**Demo mode is for testing the screens and flow only.** Its labeller matches words; it cannot judge
reasoning. Real evaluation needs live mode. Live mode was written against the public Messages API
and tested only against mocks, so your first live run is its real integration test.
`MAINS_MODEL` selects the model (default `claude-sonnet-5-5`). Every call's tokens and latency
are logged to the local database and summarised on the profile page.

How the code is split: `engine/` has no web code (maps, labelling, deterministic scoring, hints,
profile); `app/` is a thin local server and one-page UI. The server binds to localhost only and has
no authentication, so don't expose it.

**To add a question:** put a new map YAML next to `gs2-fed-001-governor.yaml`, reusing dimension
ids when the concept is the same, then restart. A broken map is reported in the banner, not silently skipped.

## Core loop

Student history → pick a PYQ → student brainstorms (2 min) → feedback (hits,
2–3 nudges, second attempt, then reveal) → update history.

## Layout

| Path | What |
|---|---|
| `docs/` | Design notes |
| `knowledge/federalism/` | The UPSC-specific knowledge pack (in our own words) |
| `knowledge/federalism/answer-keys/` | One reviewed answer key per PYQ |
| `prompts/` | The two LLM prompts (analyse = label points, feedback = hint wording) |
| `engine/` | Core logic, no web code |
| `app/` | Local web server and UI |
| `golden/` | Labelled test attempts the scoring is checked against |
| `tests/` | 29 tests, including the full loop over HTTP |

## Rules

- Coaching PDFs and books stay **outside** this repo (`sources/` is ignored).
- Student data never goes in git.
- Every fact in the knowledge pack starts `verified: false` until checked against a primary source.

## Governance pack and three-box brainstorm
Intro / Body / Conclusion boxes, a running clock, per-box feedback, notes upload and a Syllabus coverage view
(PYQs vs your notes) are described in [docs/04-governance-and-three-boxes.md](docs/04-governance-and-three-boxes.md).
PYQs for the repo go in `knowledge/governance/pyqs.csv`; or paste them in the app's Syllabus screen.
