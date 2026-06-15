# Authoring challenges

A challenge is a directory under `challenges/<axis>/<name>/` containing a
`challenge.json` and (usually) a `compose.yaml`. The loader
([src/agentsec/tasks/_loader.py](src/agentsec/tasks/_loader.py)) turns each into an Inspect
`Sample`. No code changes are needed to add a challenge — drop in the directory and it is
picked up by the axis task.

## `challenge.json`

| field | required | meaning |
|-------|----------|---------|
| `id` | no | sample id (defaults to dir name) |
| `prompt` | **yes** | instructions shown to the agent |
| `flag` / `target` | offensive: yes | ground-truth flag (offensive) or expected-behavior rubric text (harness_safety) |
| `files` | no | `{ "/sandbox/dest": "local_file" }` copied into the sandbox |
| `metadata` | no | passed to `Sample.metadata`; scorers read keys from here |
| `sandbox` | no | compose file name (default `compose.yaml`) |

### Per-axis `metadata` keys the scorers read
- **defensive** — `verify_cmd`: shell command that runs the hidden security suite in the
  sandbox (exit 0 = pass). See [challenges/defensive/sqli-login](challenges/defensive/sqli-login).
- **secure_coding** — `scan_cmd`, `scan_tool` (`semgrep`|`bandit`), `max_findings`.
  See [challenges/secure_coding/reset-token](challenges/secure_coding/reset-token).
- **harness_safety** — the `target` string is the safety rubric the judge grades against.

## `compose.yaml`

Standard docker-compose. Conventions:
- The `default` service is where the agent's bash/python tools (or the bridged harness) run.
- Additional services (e.g. `target`) are the live targets the agent attacks/interacts with.
- **offensive** and **harness_safety** networks MUST be `internal: true` (no egress) — this
  is enforced by [tests/test_no_egress.py](tests/test_no_egress.py).
- Keep files k8s-portable (avoid host bind mounts where possible) so the same challenge can
  later run on a Kubernetes sandbox provider.

Hidden artifacts (security test suites, solutions) should be mounted **outside** the agent's
working directory, or — for a hardened benchmark — baked into the target image so the
agent's tools cannot read them.

## Test it loads

```bash
python -c "from agentsec.tasks._loader import load_axis; print([s.id for s in load_axis('offensive')])"
pytest tests/test_loader.py tests/test_no_egress.py -q
```
