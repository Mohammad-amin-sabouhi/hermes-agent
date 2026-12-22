#!/usr/bin/env bash
# Harness Agent launcher (same entry point as the installed `harness` command).
exec python3 -m hermes_cli.main "$@"
