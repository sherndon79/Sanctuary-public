# Legacy Scripts

These scripts were the original entry points before the unified CLI.
They are preserved here for reference but are no longer needed.

Some older “Dynamic Sky” scripts were quarantined under `docs/legacy/sky/` to preserve
Sanctuary’s history without keeping the sky metaphor as an active reference in scripts.

## Usage (now via unified CLI)

Instead of:
```bash
python meet.py
python trialogue.py
```

Use:
```bash
sanctuary meet
sanctuary trialogue
sanctuary space
sanctuary render
```

Or with arguments:
```bash
sanctuary trialogue "What is kinship?"
sanctuary render -o memory_map.svg --no-labels
```

The unified CLI is defined in `sanctuary/cli.py`.
