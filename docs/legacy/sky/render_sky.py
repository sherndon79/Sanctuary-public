#!/usr/bin/env python3
"""
Legacy: Render the Dynamic Sky (prototype) - Visual constellation map.

Usage:
    python render_sky.py                    # Default output: sanctuary_sky.svg
    python render_sky.py -o my_sky.svg      # Custom output path
    python render_sky.py --no-labels        # Hide star labels (cleaner view)
"""

from sanctuary.memory.sky_visual import main

if __name__ == "__main__":
    main()
