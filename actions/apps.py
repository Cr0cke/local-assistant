import configparser
import difflib
import re
import shlex
import subprocess
from pathlib import Path

from actions import action

DESKTOP_DIRS = [
    Path("/usr/share/applications"),
    Path.home() / ".local/share/applications",
]

# Optional friendly aliases -> actual .desktop Name or executable
ALIASES = {
    "browser": "firefox",
    "terminal": "kitty",
    "files": "dolphin",
    "editor": "visual studio code",
}


def _discover_apps() -> dict[str, list[str]]:
    """Scan XDG application directories and map lowercase app names to clean Exec commands."""
    apps: dict[str, list[str]] = {}

    for directory in DESKTOP_DIRS:
        if not directory.is_dir():
            continue

        for desktop_file in directory.glob("*.desktop"):
            parser = configparser.ConfigParser(interpolation=None)
            try:
                parser.read(desktop_file, encoding="utf-8")
            except Exception:  # noqa: BLE001
                print("Error: Couldn't parse .desktop file")
                continue

            if "Desktop Entry" not in parser:
                continue

            entry = parser["Desktop Entry"]

            # Skip hidden entries, non-applications, or terminal-only tools
            if entry.get("Type") != "Application":
                continue
            if entry.get("NoDisplay", "false").lower() == "true":
                continue
            if entry.get("Hidden", "false").lower() == "true":
                continue
            if entry.get("Terminal", "false").lower() == "true":
                continue

            name = entry.get("Name", "").strip()
            raw_exec = entry.get("Exec", "").strip()
            if not name or not raw_exec:
                continue

            # Strip freedesktop field codes (%u, %U, %f, %F, %i, %c, %k, etc.)
            cleaned_exec = re.sub(r"%[a-zA-Z]", "", raw_exec).strip()
            try:
                cmd = shlex.split(cleaned_exec)
            except ValueError:
                continue

            if not cmd:
                continue

            # Index by both the display Name (e.g. "visual studio code") and .desktop stem (e.g. "code")
            apps[name.lower()] = cmd
            apps.setdefault(desktop_file.stem.lower(), cmd)

    return apps


@action
def list_installed_apps(filter_query: str = "") -> str:
    """List discovered desktop applications, optionally filtered by a search keyword."""
    apps = _discover_apps()
    names = sorted(set(apps.keys()))
    if filter_query.strip():
        q = filter_query.strip().lower()
        names = [n for n in names if q in n]
    if not names:
        return "No matching applications found."
    return ", ".join(names[:40])


@action
def launch_app(app_name: str) -> str:
    """Launch any installed GUI desktop application by name (e.g., firefox, steam, code, vlc)."""
    apps = _discover_apps()
    query = app_name.strip().lower()
    query = ALIASES.get(query, query)

    # 1. Exact match
    cmd = apps.get(query)

    # 2. Substring match (e.g. "code" -> "visual studio code")
    if not cmd:
        for name, candidate_cmd in apps.items():
            if query in name:
                cmd = candidate_cmd
                query = name
                break

    # 3. Fuzzy match for minor typos
    if not cmd:
        matches = difflib.get_close_matches(query, apps.keys(), n=1, cutoff=0.7)
        if matches:
            query = matches[0]
            cmd = apps[query]

    if not cmd:
        return f"Could not find an installed application matching '{app_name}'."

    subprocess.Popen(
        cmd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return f"Launched {query}."
