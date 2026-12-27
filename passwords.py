"""Interactive password setup for FileDrop."""
import os
import secrets
import sys
from getpass import getpass
from pathlib import Path
from werkzeug.security import generate_password_hash


def choose(role, other=None):
    while True:
        value = getpass(f"{role} password [Enter = generate]: ")
        if not value:
            value = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789") for _ in range(12))
            if value != other:
                print(f"  {role} password generated.")
                return value, True
            continue
        if len(value.strip()) < 12:
            print("  Use at least 12 characters, or press Enter to generate.")
        elif value == other:
            print("  Use a different password for uploads.")
        elif getpass(f"Confirm {role.lower()} password: ") != value:
            print("  Passwords do not match. Try again.")
        else:
            return value, False


def setup(root, first=False):
    print("FileDrop  /  Access setup\nEnter for 12 random characters  ·  12+ characters for manual entry  ·  Ctrl+C to cancel")
    try:
        admin = choose("Admin")
        if first:
            print("Public uploads enabled. Set an upload password later in Admin > Settings.")
            upload = (secrets.token_urlsafe(32), False)
        else:
            upload = choose("Upload", admin[0])
        pairs = {"admin": admin, "upload": upload}
        if any(auto for _, auto in pairs.values()):
            input("Pause recording or screen sharing. Press Enter to reveal generated passwords: ")
            alternate = sys.stdout.isatty() and os.getenv("TERM", "dumb") != "dumb"
            try:
                if alternate:
                    print("\033[?1049h\033[2J\033[H", end="")
                for role, (value, auto) in pairs.items():
                    if auto:
                        print(f"{role.title():8}  {value}")
                input("Save these in a password manager now. Press Enter when saved: ")
            finally:
                if alternate:
                    print("\033[?1049l", end="", flush=True)
    except (KeyboardInterrupt, EOFError):
        raise SystemExit("\nCancelled. Passwords unchanged.") from None
    os.umask(0o077)
    for role, (value, _) in pairs.items():
        (root / (role + ".new")).write_text(generate_password_hash(value))
    for role in pairs:
        (root / (role + ".new")).replace(root / role)
    print("Passwords saved.")


if __name__ == "__main__":
    setup(Path(os.environ.get("STORE", "data")))
