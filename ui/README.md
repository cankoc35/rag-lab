# Local RAG demo

Run commands from the repository root.

## Recorded mode

Start the server, then open [localhost:8000](http://localhost:8000).

```bash
python3 -m ui.server
```

Choose a benchmark question by ID, by its position from 1 to 200, or with
**Random**. Switch between Router, Simple, Enhanced, and Agentic while the
question stays fixed. Select **Replay question** to play the trace at its
recorded speed. The timeline shows each step as it starts and reveals its
output when it finishes. The answer appears at the end of the recording.
Select **2×** or **4×** for a faster replay, **Pause** to inspect a step,
or **Skip to answer** for the completed view. Use **Back** and **Next** to
inspect trace steps. Select an answer citation to open its source.

The demo reads 800 local recordings from `outputs/ui/recorded/`. The
recordings come from the December 20 medium run and include the persisted
PostgreSQL spans. Recorded mode uses local files and makes no model requests.

If the recordings are missing or predate timed replay, start PostgreSQL
and export them once. The export reads the saved comparison and its exact
trace IDs. It requires the local evaluation artifacts and PostgreSQL records.

```bash
PYTHONPATH=src:. uv run --offline --no-project --env-file .env \
  --python 3.11 --with 'psycopg[binary]==3.3.8' \
  python -m ui.server --export-recordings
```

## Live mode

Stop the Recorded server with Ctrl+C. Start the same app with Live enabled.

```bash
PYTHONPATH=src:. uv run --offline --no-project --env-file .env \
  --python 3.11 --with-requirements scripts/run_evaluation.py \
  python -m ui.server --live
```

Live mode needs PostgreSQL, the local embedding and reranking models, and
an OpenAI API key with available credit. The first live request loads
the models. Select **Live**, enter a question, choose a workflow, and
select **Run live**. Only this action starts a paid request. The browser
reads new trace steps as the workflow runs. Recorded mode is available
on the same server and remains the default.

The live workflow settings match the medium evaluation profiles. The API
cost shown uses the project's recorded token prices.
