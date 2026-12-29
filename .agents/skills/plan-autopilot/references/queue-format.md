# queue.json format

The driver reads this file, and after the plan is approved only the driver writes it.

```json
{
  "version": 1,
  "slices": [
    {"id": "AUTH-1", "title": "Sign up with email", "spec": "docs/specs/AUTH-1.md", "deps": []},
    {"id": "AUTH-2", "title": "Sign in", "spec": "docs/specs/AUTH-2.md", "deps": ["AUTH-1"]}
  ]
}
```

- `id` is the backlog ID; `title` its story; `spec` the path the spec has or will have (it need not exist yet:
  the run writes it with `write-spec`).
- `deps` lists IDs that must be `done` first. List slices in build order; the driver takes the first one whose
  deps are done.
- The driver adds `status` (`todo`, `done`, `deferred`, `input-required`), `attempts`, `review_rounds` and
  `notes`. To retry a parked slice after resolving it, set its `status` back to `todo`.

Profiles (`claude`, `codex`, `opencode`, `pi`, `gemini`) are defined in `scripts/autopilot/profiles.toml`. Add a
`[profiles.<name>]` table to `config.toml` for another CLI: `command` (argv list), optional `model_args` with a
`{model}` placeholder, `prompt = "arg"` or `"stdin"`, and an optional `prompt_flag`.
