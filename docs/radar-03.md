# RADAR-03 — Context-aware Cognitive Radar

## Start daily work (Windows)

Install the small YAML dependency only if missing (`python -m pip install -r requirements.txt`). The existing ZeroModel checkout remains required.

```powershell
cd C:\Projects\radar
.\radar.cmd --archive .\experiments\local-results\cr02a\snapshot.sqlite --profile writer-development --roam-origin http://127.0.0.1:8799
```

Open http://127.0.0.1:8796/ for the local reference interface. Select a context profile, optionally enter today's task/chapter/branch as text, and click **Apply context**. Switching profiles clears staged evidence and old discoveries, preserves conversation history, and refreshes the latest recorded turn using the new scope. Select explicitly; no working-directory auto-detection. The profile preference controls whether the radar starts collapsed when context changes. Use `--profile radar-development` or any available ID to set the initial context. Without `--profile`, the existing RADAR-02 `--git-repo` workflow remains available; it has no profile chooser.

Pi Roam 1.10.0: in your normal terminal, use `pi-roam apply` to build/reload the already installed local plugin and refresh the browser. Enable Radar with the private token provided by the newly started bridge. The active profile name appears beside the indicator. Expand it, choose a profile, enter an optional session task, and apply. Profile selection applies only to this conversation. The bridge observes committed human prompts as before; no instructions from a profile are sent to the conversational AI. If the plugin was not installed, see RADAR-02 startup instructions. Keep owner links and bridge tokens private.

## Profiles

The five checked-in examples reference locally verified directories and Git roots:

| ID | Activity | Sources |
|---|---|---|
| `writer-development` | Writer engineering | History (Writer), Writer/Workbench/ZeroModel Git |
| `radar-development` | Radar engineering | History (Radar/ZeroModel), Radar/ZeroModel Git |
| `software-development` | Local infrastructure | History (Workbench/History/Worker), corresponding Git roots |
| `book-editing` | Retrieval book writing/editing | History (retrieval/embeddings), retrieval book Git |
| `research` | Radar research | History (Radar/retrieval/experiment), Radar Git |

`profiles/*.yaml` uses a strict version-1 schema. This follows the small versioned configuration approach observed in Worker (`worker.models.yaml`), Writer (`writer.toml`, `config/*.yaml`), and the configuration modules of Workbench and History; no Hydra runtime is needed. Copy a profile, assign a unique ID, edit paths and settings, then restart Radar. `--profiles PATH` selects a different directory; `--profile ID` is mandatory when using a profile directory. Loading a profile directory explicitly authorizes all listed directories/repositories in those files as *selectable local scopes*, not as an instruction to scan them simultaneously. YAML is safe-loaded with duplicate keys and aliases rejected, bounded sizes, strict keys/types, existing absolute paths, exact Git roots, and repository/document containment under explicit authorized directories. A missing or malformed profile prevents startup with an error; invalid runtime selection leaves the prior explicit scope unchanged and reports an error. Legacy `--git-repo` cannot be combined with profiles.

Persistent context identifies the project, working directory, objectives, authorized directories, relevant documents, providers and settings. Session context is a bounded free-text task (e.g. active book/chapter/branch). Dynamic context is the latest committed user turn (or locally recorded turn). Search uses current turn plus optional session task, not the profile's objective prose. History topic tokens constrain eligible messages and use lexical matching; topics are not a security ACL or verified project classification. Git uses an explicitly mentioned authorized repository when present; otherwise the active project root for recent-commit intent, or authorized repositories for lexical queries. Source scopes are never unioned with another profile. The `priority` list orders `git` and `history`; a slot is reserved for each when both yield results and the cap permits. Priority is not a semantic classifier of failed approaches or previous decisions. Limits are 1–12 displayed candidates, up to 3,000 History rows, up to 80 first-parent commits per scoped Git repository, and configurable capped provider budgets (History <=15s, Git <=8s). OS/subprocess cleanup can exceed a nominal budget. No code tree walks, remote fetches, document reading or research provider is introduced. Document paths and objectives are metadata for future providers; Git currently searches HEAD, not the named session branch.

## Evidence and privacy

The ZeroModel canonical artifact binds the local session identity, conversation and context revisions, profile ID, version and YAML digest, persistent and session context, effective authorized scope, policy and observed coverage. A switch cancels older searches and checks event identity before publication. Evidence actions require the current artifact identity; attachments cannot survive a context switch. Both radar views draw from the same state. The reference app stores sessions only in memory. Roam still requires explicit copying/pasting of selected evidence, not automatic injection. Feedback is local, with profile ID and context revision; no private excerpts are added to receipts. Do not copy private evidence into an external model unless authorized.

## Verification

- 32 automated tests pass, including the four focused context tests and all 28 earlier tests. Tests cover strict profile validation, containment, task-sensitive History/Git scope, cancellation and stale evidence rejection, authenticated bridge scope switching and conversation isolation.
- Real archive snapshot and Writer HEAD: browser smoke returned five mixed candidates, changed profile to Radar, refreshed the source scope, cleared staged attachments, retained conversation, generated a new artifact, and reported no page errors. A real authenticated loopback bridge smoke also verified the default project inferred for a recent-commit question and profile change. It is not a live Pi Roam UI or model conversation test.
- Pi Roam's installed plugin checker returns no findings. The actual reloaded Pi Roam UI requires an owner-session check; no inference was made.
- Existing CR-02 research and local private-data exclusions are untouched. No commit was made (Git metadata is read-only in this environment). No repository outside Radar was modified.

Reproduce the focused smoke:

```powershell
$env:PYTHONPATH='C:\Projects\zeromodel\packages\core\src;C:\Projects\zeromodel\packages\artifacts\src'
python -B -m unittest discover -s tests -v
python -B -m radar_app.smoke_profiles --archive experiments/local-results/cr02a/snapshot.sqlite
pi-roam plugin check .\roam-plugin
```
