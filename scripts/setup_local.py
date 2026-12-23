"""One-command, local-only setup. Existing environment files and volumes are preserved."""

from __future__ import annotations

import argparse
import os
import secrets
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def environment(path: Path, port: int) -> bool:
    """Create credentials exclusively. Concurrent or repeated invocations never overwrite."""
    if os.getuid() == 65532:
        raise ValueError("UID 65532 is reserved for runtime isolation")
    values = {
        "replace_with_random_bootstrap_password": secrets.token_urlsafe(32),
        "replace_with_random_writer_password": secrets.token_urlsafe(32),
        "replace_with_random_reader_password": secrets.token_urlsafe(32),
        "replace_with_random_meta_password": secrets.token_urlsafe(32),
        "replace_with_your_gemini_api_key": "",
    }
    text = (ROOT / ".env.example").read_text()
    for old, new in values.items():
        text = text.replace(old, new)
    text = text.replace(
        "CUSTODIAN_OWNER_UID=\n", f"CUSTODIAN_OWNER_UID={os.getuid()}\n"
    )
    text = text.replace("APP_PORT=8000\n", f"APP_PORT={port}\n")
    try:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return False
    with os.fdopen(descriptor, "w") as stream:
        stream.write(text)
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Start the bounded local Level 1 stack"
    )
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--project", default="custodian")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("port must be between 1024 and 65535")
    created = environment(args.env_file, args.port)
    print(
        "Created private local configuration."
        if created
        else "Preserved existing configuration."
    )
    command = [
        "docker",
        "compose",
        "--env-file",
        str(args.env_file),
        "-p",
        args.project,
    ]
    env = dict(os.environ, INVESTIGATION_ENABLED="false")
    for operation in (
        ["up", "-d", "--wait", "--wait-timeout", "90", "db"],
        ["build", "api", "simulator", "migrate"],
        [
            "run",
            "--rm",
            "--no-deps",
            "migrate",
            "python",
            "-m",
            "logiflow.migrate",
            "--preserve-credentials",
        ],
        [
            "up",
            "-d",
            "--no-deps",
            "--wait",
            "--wait-timeout",
            "120",
            "api",
            "simulator",
        ],
    ):
        subprocess.run(command + operation, cwd=ROOT, env=env, check=True)
    print("Local dashboard started. The configured APP_PORT is bound to 127.0.0.1.")
    print(
        "Automatic investigations are disabled for this startup. No provider call was requested."
    )


if __name__ == "__main__":
    main()
