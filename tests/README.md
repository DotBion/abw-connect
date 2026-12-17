# Tests

The suite runs fully offline in mock mode. No AWS credentials are needed.

## Layout

- `unit/`: focused tests for the resolver, verifier, presenter, source recovery, doc IDs, KB sidecars and package layout.
- `api/`: FastAPI endpoint tests for health and chat.
- `integration/`: end-to-end pipeline tests, including replays of recorded Bedrock responses.
- `test_evals.py`: runs the RAG eval set as part of pytest.
- `fixtures/`: recorded responses used by the replay tests (`live_ad4808`, `live_d55b08d`).
- `conftest.py`: shared fixtures for the in-memory store, local index and retriever.

## Running

From the repo root, with the backend virtualenv active:

```bash
pip install -r backend/requirements.txt
pytest -q
PYTHONPATH=backend python -m evals.run_evals
```

Expected: 220 tests passed and 25/25 evals passed.
