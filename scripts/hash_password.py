"""Generate a PBKDF2 administrator password hash for ADMIN_PASSWORD_HASH."""
from getpass import getpass

from shiva.security import make_password_hash

if __name__ == "__main__":
    first = getpass("New administrator password: ")
    second = getpass("Repeat password: ")
    if first != second or len(first) < 12:
        raise SystemExit("Passwords must match and contain at least 12 characters.")
    print(make_password_hash(first))
