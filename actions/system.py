import datetime
import subprocess

from actions import action


@action
def get_current_time() -> str:
    """Get the current local date and time."""
    return datetime.datetime.now().strftime("%A, %Y-%m-%d %H:%M:%S")


@action
def run_safe_command(command: str) -> str:
    """Run a read-only system status command (uptime, df -h, free -h, uname -a, whoami)."""
    allowed = ("uptime", "df", "free", "uname", "whoami", "ls")
    if not command.strip().startswith(allowed):
        return f"Blocked: only {allowed} commands are permitted."
    result = subprocess.run(command, check=False, shell=True, capture_output=True, text=True, timeout=5)
    return result.stdout.strip() or result.stderr.strip()
