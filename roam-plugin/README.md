# Cognitive Radar

Web header facet for Pi Roam 1.10.0. Enable a specific conversation with a private
local Radar bridge token. The latest committed human user prompt (maximum 4,000
characters) is observed through the authorised read contract; no tool results,
assistant reasoning, images or automatic submissions. Stop observing by disabling
the header or leaving the conversation. Copy staged, re-resolved evidence and
paste it explicitly only if appropriate for the conversation's inference provider.

The local bridge must be running on port 8796 and configured for the exact local
Roam web origin. No automatic provider selection, remote requests or injection.
See ../docs/radar-02.md for startup instructions.

## RADAR-03 profiles

When the bridge starts with `--profile writer-development`, expand the indicator to select another validated local profile and optionally set a session task, then Apply context. Profile changes clear staged evidence, preserve the conversation and refresh discovery. Reload the installed plugin with `pi-roam apply`. See ../docs/radar-03.md for configuration and verification limits.
