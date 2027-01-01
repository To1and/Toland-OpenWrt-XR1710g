#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read-only attribution check for the maintainer's own commits on top of origin/main."""
import json
import re
import subprocess
import sys


def read(*args):
    return subprocess.check_output(args, text=True).rstrip("\n")


def require(ok, message):
    if not ok:
        raise SystemExit("REVIEW: " + message)


def main():
    name = read("git", "config", "--get", "user.name")
    email = read("git", "config", "--get", "user.email")
    identity = f"{name} <{email}>"
    require(name.strip() and email.strip(), "missing Git identity")
    require(not re.search(r"\b(codex|chatgpt|openai|claude)\b", identity, re.I),
            "unexpected assistant identity")
    for role in ("AUTHOR", "COMMITTER"):
        effective = read("git", "var", f"GIT_{role}_IDENT").rsplit(" ", 2)[0]
        require(effective == identity, f"effective {role} differs from Git config")

    user = json.loads(read("gh", "api", "--hostname", "github.com", "user",
                           "--jq", "{login,id,email}"))
    login = user["login"]
    require(login == "To1and", "unexpected GitHub account")
    known = {user["email"] or "", f"{user['id']}+{login}@users.noreply.github.com"}
    require(email.casefold() in {address.casefold() for address in known},
            "cannot match this address to the public profile or ID-based noreply address")

    base = "origin/main"
    require(subprocess.run(["git", "merge-base", "--is-ancestor", base, "HEAD"]).returncode == 0,
            "fetch and inspect divergent history before pushing")
    commits = read("git", "rev-list", base + "..HEAD").splitlines()
    for sha in commits:
        author, committer, body = read("git", "show", "-s", "--format=%an <%ae>%x00%cn <%ce>%x00%B",
                                       sha).split("\0", 2)
        require(author == committer == identity, f"{sha}: review author and committer")
        require(not re.search(r"^(?:co-authored-by:|assisted-by:|generated (?:by|with)\b).*"
                              r"\b(codex|chatgpt|openai|claude)\b", body, re.I | re.M),
                f"{sha}: review automatic attribution")
    print(f"PASS: {login}, effective author and committer, {len(commits)} commit(s) since {base}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError):
        sys.exit("REVIEW: cannot verify Git identity, GitHub profile or remote history")
