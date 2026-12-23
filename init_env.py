"""Generate an untracked environment for local Compose use without replacing an existing one."""
import os
import secrets
from pathlib import Path

if __name__ == "__main__":
    target = Path(__file__).with_name(".env")
    try:
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise SystemExit("Keeping your existing .env unchanged.")
    with os.fdopen(fd, "w") as out:
        for key in ("SC_SECRET", "MYSQL_PASSWORD", "MYSQL_ROOT_PASSWORD"):
            print(f"{key}={secrets.token_hex(40)}", file=out)
        print("SC_LOCAL=1\nSC_HOSTS=127.0.0.1,localhost\nSC_TRUST_PROXY=0", file=out)
    print("Created .env for local testing. Keep this file private.")
