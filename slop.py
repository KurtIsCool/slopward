#!/usr/bin/env python3
"""Compatibility entrypoint. Prefer python slopward.py."""
import sys
from slopward import main

if __name__ == '__main__':
    sys.exit(main())
