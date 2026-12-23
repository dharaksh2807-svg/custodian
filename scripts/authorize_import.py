"""Create a dedicated import-only capability in the local ignored environment."""
import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env = root / ".env"
text = env.read_text()
if any(line.startswith("PORTABLE_IMPORT_TOKEN=") and line.partition("=")[2].strip() for line in text.splitlines()):
    raise SystemExit("Import capability already configured. Preserve the existing value.")
value = secrets.token_urlsafe(32)
with env.open("a") as stream:
    stream.write("\nPORTABLE_IMPORT_TOKEN=" + value + "\n")
os.chmod(env, 0o600)
path = root / ".local/import-capability.txt"
path.parent.mkdir(exist_ok=True)
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
with os.fdopen(fd, "w") as stream:
    stream.write(value)
print("Import-only capability stored in .local/import-capability.txt. Restart the API to enable it.")
