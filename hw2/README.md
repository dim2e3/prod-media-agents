# Homework 2: Media Agent

Task: https://github.com/DataTalksClub/production-ai-agents-for-media-generation/blob/main/cohorts/2026/homework/02-multi-agent-media-workflows/homework.md

Course code is copied from `02-multi-agent-media-workflows/code` (unchanged): `gen.py`, `agent_utils.py`,
`gpu_utils.py`, `job_gen.py`, notebooks `03-gpu-tools.ipynb`, `04-judge-loop.ipynb`, and `judge-fixtures/`.

## Setup

1. `uv sync --project hw2` (already done: nebius-serverless, pydantic-ai, jupyter).
2. Create `hw2/.env` from `env.example.txt`:
   - Q4-Q6 (no GPU) need only `NEBIUS_API_KEY` (Token Factory key).
   - Q1-Q3 (GPU) also need `BUCKET`, and the `nebius` CLI with a profile (not installed yet; hw1 used the console only).
3. `uv run --project hw2 jupyter lab` from `prod-media-agents`, open the notebooks.

## Answers

Deviation: no Token Factory account, so the agent and judge use OpenAI `gpt-4o-mini` (see `agent_utils.py`)
instead of `zai-org/GLM-5.3-Flash`. Q4-Q6 are in `04-answers.ipynb` (with outputs).

- Q4: 2 of 3 PASS (the signature image `h100_k01_illustration.png` also got PASS, the judge missed it)
- Q5: 10 of 15 match (the judge passed the signature image 5/5, so 5 false acceptances); closest option: 9
- Q6: 2 reviews in `card.reviews`; `card.clips` is NOT empty: a video was made, because gpt-4o-mini
  gave PASS to the keyframe with the signature (with the course's model, no video is expected)
- Q1: 3 tool calls (`start_endpoint`, `generate_image`, `stop_endpoint`) -> **3**
- Q2: `len(options)` = 5. gpt-4o-mini got the refusal for 6 prompts, then made a Job with 3 prompts and,
  despite "call it only once", a second Job with 2 prompts. 5 is between 4 and 6; the course's path is
  refusal -> 4 prompts -> 4 images -> **4**
- Q3: Job 1: 220.7 s (3 images), Job 2: 219.8 s (2 images). Total 440.5 s = $0.253 for 5 images = $0.051
  per image -> closest option **$0.03** (the course's 4-image, 210 s run is $0.03)
- Run in `03-answers.ipynb` (last cell failed: `seconds` is local to the tool, values are from its
  `SECONDS` prints)
- Cleanup: Endpoint deleted, both Jobs COMPLETED, nothing running (`nebius ai endpoint list` is empty)
