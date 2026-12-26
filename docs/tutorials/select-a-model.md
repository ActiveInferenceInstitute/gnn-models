# Follow a noisy observation from source to posterior

Run these commands in the checkout with Python 3.14 or 3.15 and uv.

```sh
uv sync --locked
uv run --locked gnn-models show two_state_bistable
uv run --locked gnn-models source two_state_bistable > two_state_bistable.md
uv run --locked gnn-models record two_state_bistable > two_state_bistable.json
uv run --locked gnn-models verify two_state_bistable
```

The source defines equiprobable states and an observation matching the true state with probability 0.8. Observation zero updates the two state probabilities to 4/5 and 1/5. The record names the source file and gives the SHA-256 of its bytes. Use the exported Markdown when a tool accepts a model file and the JSON when a tool explicitly accepts `gnn-model-record/v1`.

Try `uv run --locked gnn-models verify factorized_posterior`. The output now lists two state-factor sizes and two modality sizes. Its reference is structural. A consumer that only handles a flat likelihood should report the unsupported scope.
