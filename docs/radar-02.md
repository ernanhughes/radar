# RADAR-02 — Daily-use reference host and Pi Roam adapter

## Start the reference host

```powershell
cd C:\Projects\radar
.\radar.cmd --archive .\experiments\local-results\cr02a\snapshot.sqlite --git-repo C:\Projects\Writer
```

Open http://127.0.0.1:8796/. Radar starts collapsed; the circle shows the live candidate field. Expand to inspect, stage or dismiss evidence. Collapse without losing turns. Try `What were our last commits on Writer?`. History points are blue; Git points are green. No inference is performed by this host.

Each `--git-repo` grants read-only access to one exact local repository root, not its parent directory. Name that repository in the question. Git uses at most 80 first-parent HEAD commits per named repository and shows at most three matches (latest first for recent-commit questions); subjects and timestamps are retained with exact commit IDs. No diffs, file contents, working-tree changes, remote calls or source-code promotion. The combined display is capped at five candidates. History remains the RADAR-01 bounded lexical provider. Both views resolve the same ZeroModel evidence snapshot.

## Pi Roam 1.10.0 (local web adapter)

In your normal Windows terminal, using your own Pi Roam profile:

```powershell
pi-roam start
pi-roam plugin check C:\Projects\radar\roam-plugin
pi-roam plugin install C:\Projects\radar\roam-plugin
```

Use the actual loopback origin printed by Pi Roam (default port 8799). In another terminal:

```powershell
cd C:\Projects\radar
.\radar.cmd --archive .\experiments\local-results\cr02a\snapshot.sqlite --git-repo C:\Projects\Writer --roam-origin http://127.0.0.1:8799
```

Open the Pi Roam owner page using your normal sign-in procedure. Select a conversation and enable Radar using the private bridge token printed by Radar. Do not share that token. The plugin registers a native session-header contribution using the installed SDK; it reads committed human prompts only, up to 4,000 characters, and polls the local bridge. The initial committed user prompt and subsequent latest user prompts can trigger discovery. No model or assistant tool messages are sent to Radar by this adapter. Disable it in the expanded panel to stop observing. Exact loopback origin and token are required. The Pi Roam adapter is currently fixed to Radar port 8796. Do not use a remote Roam host or expose either local service publicly.

Stage evidence after inspection and source revalidation. Copy staged evidence using the explicit button and choose whether to paste into your next Roam prompt. This is intentionally not an automatic prompt submission. The standalone host can record explicit incorporation; Roam cannot confirm whether copied text was pasted. Private feedback records action metadata only. Only paste local/private evidence into an inference provider authorised to receive it.

## Verification and limitations

- 28/28 Python tests passed (including the frozen experiment tests, bridge authorization/isolation/deduplication and real temporary Git fixtures). JavaScript syntax check passed.
- Installed `pi-roam --version` reported 1.10.0; `pi-roam plugin check` reported no findings. The local Windows Roam server started in an isolated test directory, but its CLI did not recognize the running server for plugin installation from this sandbox. Full live conversation and visual plugin acceptance therefore remain unverified. Windows Roam itself warns that support is in progress. No inference request was made.
- Real archive snapshot + real Writer HEAD: 5 candidates (3 Git, 2 History) in 3.11 seconds, without partial results. The metadata-only Git path avoids an observed tree-walk stall. The browser smoke then passed both providers, expanded/collapsed navigation, source inspection, removable attachment, incorporation and disabled discovery, with no page errors.
- The first browser smoke revealed a startup race; the Record Turn control now waits for session initialization. Evidence controls wait for in-flight actions. Conversation is given the greater proportion of expanded desktop width. Nearby points can overlap; use the finding list or keyboard navigation.
- No calibration, external inference, repository modifications outside Radar, or public deployment. Existing private-data exclusions remain in place. Candidate relevance is not a claim of accuracy or usefulness.
- Git metadata can itself be private; it is displayed locally. Explicitly authorize each repository. Git search currently covers commit subjects and timestamps only, not documentation contents, diffs, other branches or architectural decisions beyond commit metadata.
- Bridge observes only latest committed human prompts while enabled; rapid intermediate turns may be skipped. Session and attachments are ephemeral. Feedback is ignored in Git. Plugin live workflow needs owner validation using the installed host; do not treat static validation as runtime qualification.
