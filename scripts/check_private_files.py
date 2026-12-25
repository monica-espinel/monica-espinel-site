#!/usr/bin/env python3
"""Fail if a private file is committed. The repository is public.

    python3 -I scripts/check_private_files.py [--since <commit>]

Private means anything .gitignore excludes (it lists the WordPress export, plugin data and
draft-only images; `git add -f` or a web upload gets past it), plus the patterns below, which
hold even if .gitignore changes. Checks every tracked file. With --since, also every file added
in the commits after <commit>, because a file added and then deleted stays in the history.
Prints file names only. Standard library only.
"""
import re
import subprocess
import sys

ALWAYS_PRIVATE = re.compile(
    r"\.wordpress\..*\.xml"           # a WordPress export, anywhere, also zipped
    r"|^source/[^/]*\.xml"
    r"|/uploads/(aioseo|aioseo-logs|wpforms)/",
    re.IGNORECASE)


def git(*args, stdin=None, ok=(0,)):
    r = subprocess.run(["git", *args], input=stdin, capture_output=True, text=True)
    if r.returncode not in ok:
        sys.exit(f"git {args[0]} failed: {r.stderr.strip()}")
    return {p for p in r.stdout.split("\0") if p}


def main(argv):
    if argv and (len(argv) != 2 or argv[0] != "--since"):
        sys.exit(__doc__)
    files = git("ls-files", "-z", "--full-name", ":/")
    if argv:
        # -m: also what a merge commit itself brings in, compared with each parent.
        files |= git("log", "-z", "-m", "--no-renames", "--diff-filter=A", "--name-only",
                     "--format=", f"{argv[1]}..HEAD")
    # check-ignore exits 1 when nothing matches.
    private = git("check-ignore", "-z", "--no-index", "--stdin", stdin="\0".join(files), ok=(0, 1))
    private |= {f for f in files if ALWAYS_PRIVATE.search(f)}
    for f in sorted(private):
        print(f"::error::Private or ignored file committed: {f}")
    if private:
        sys.exit("Remove these files from the branch's commits, not just in a new commit. If they were "
                 "pushed, treat them as public: the repository is public.")
    print(f"No private files among {len(files)} checked")


if __name__ == "__main__":
    main(sys.argv[1:])
