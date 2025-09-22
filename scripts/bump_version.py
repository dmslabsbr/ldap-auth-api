import os
from pathlib import Path


def bump_patch(version: str) -> str:
    parts = version.strip().split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        # fallback to 0.1.0
        return "0.1.0"
    major, minor, patch = map(int, parts)
    return f"{major}.{minor}.{patch + 1}"


def main() -> int:
    try:
        import subprocess

        res = subprocess.run(
            ["git", "diff", "--cached", "--name-only"], capture_output=True, text=True, check=True
        )
        changed = [line.strip() for line in res.stdout.splitlines() if line.strip()]
    except Exception:
        changed = []

    # If there are staged changes and they are not only VERSION, bump patch
    if changed and not (len(changed) == 1 and changed[0] == "VERSION"):
        version_path = Path("VERSION")
        current = version_path.read_text(encoding="utf-8").strip() if version_path.exists() else "0.0.0"
        new_version = bump_patch(current)
        version_path.write_text(new_version + "\n", encoding="utf-8")
        try:
            subprocess.run(["git", "add", "VERSION"], check=False)
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
