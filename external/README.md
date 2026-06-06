# External Reference Repositories

This directory is for **local-only, read-only** reference repositories used during development.

These repos are **NOT committed** to this repository. They must not be modified.

## Required External Repos (optional, local only)

### TradingAgents

Used as reference for multi-agent bull/bear debate architecture.

Clone locally as:

```
external/TradingAgents
```
or
```
external/TradingAgents-main
```

The pipeline works fully without TradingAgents installed.
Set `TRADINGAGENTS_ENABLED=true` only after local setup.

### OpenClaw

Used as reference for notification/channel/gateway architecture.

Clone locally as:

```
external/OpenClaw
```
or
```
external/openclaw-main
```

The pipeline works fully without OpenClaw. OpenClaw integration is sidecar-only.

## Policy

- Do **not** commit these directories to this repository.
- Do **not** modify any files under `external/`.
- Do **not** vendor-copy large blocks of external code into `src/`.
- If useful logic is found, create adapters/wrappers under `src/`.

## .gitignore

These paths are excluded from git tracking:

```
external/TradingAgents/
external/TradingAgents-main/
external/OpenClaw/
external/openclaw-main/
```
