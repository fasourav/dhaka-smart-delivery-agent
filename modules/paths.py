# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: modules/paths.py - Find project files from any working folder
# ------------------------------------------------------------

"""Find project files no matter which folder the program was started from."""

from pathlib import Path


def project_root() -> Path:
    """The folder that contains agent/, modules/, data/ and app/."""
    return Path(__file__).resolve().parents[1]


def resolve_path(path: str) -> Path:
    """Return path if it exists, otherwise look for it inside the project."""
    candidate = Path(path)
    if candidate.is_file():
        return candidate
    inside = project_root() / path
    if inside.is_file():
        return inside
    return candidate
