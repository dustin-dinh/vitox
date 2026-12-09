"""Rebuild the preliminary ViHSD EDA from the pinned local source archive."""

from pathlib import Path

from vitox.eda import run

if __name__ == "__main__":
    result = run(Path(__file__).resolve().parents[2])
    print("Created four PNG/SVG figures and aggregate results; original splits, C1 pending.")
    print("Train rows:", result["metrics"]["splits"]["train"]["rows"])
    print("Test rows:", result["metrics"]["splits"]["test"]["rows"])
