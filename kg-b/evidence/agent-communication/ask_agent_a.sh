#!/usr/bin/env bash
# Relay: starts Agent A as an independent one-shot Claude Code process in Agent A's own folder.
# Agent B may run this script but has no directory access to Agent A's folder itself.
set -euo pipefail
cd /c/biu01/HW4-agents/agent-a-country
exec claude -p "$1" --allowedTools "Bash(graphify query:*)" --output-format text < /dev/null
