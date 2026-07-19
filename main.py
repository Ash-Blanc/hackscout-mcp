"""Entrypoint for CLI and Prefect Horizon.

Horizon looks for a FastMCP object named mcp / server / app in the entrypoint
file (default: main.py). Re-export it from the real package module.
"""

from app.main import main, mcp

# Horizon / fastmcp inspect: main.py → mcp
__all__ = ["mcp", "main"]

if __name__ == "__main__":
    main()
