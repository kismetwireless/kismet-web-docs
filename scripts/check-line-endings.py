#!/usr/bin/env python3
# Fail if a change flips a file's line endings: a file with CRLF lines that
# loses most of them, or an LF file where more than half the lines become
# CRLF.  Editors that rewrite a CRLF file as LF turn a 2-line edit into a
# whole-file diff.  Compares each file changed between BASE (default
# origin/main) and the working tree, or HEAD with --head.  Run it in the repo.
# Usage: check-line-endings.py [--head] [BASE]

import subprocess
import sys

MIN_FLIPS = 3


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE,
                          stdin=subprocess.DEVNULL).stdout


def blob(ref, path):
    r = subprocess.run(["git", "cat-file", "blob", f"{ref}:{path}"], stdout=subprocess.PIPE,
                       stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    return r.stdout if r.returncode == 0 else None


def counts(data):
    return data.count(b"\n"), data.count(b"\r\n")


def main():
    args = sys.argv[1:]
    head = "--head" in args
    args = [a for a in args if a != "--head"]
    if len(args) > 1 or any(a.startswith("-") for a in args):
        sys.exit("usage: check-line-endings.py [--head] [BASE]")
    base = args[0] if args else "origin/main"

    try:
        git("rev-parse", "--verify", "-q", base + "^{commit}")
        diff = ["diff", "--name-only", "-z", "--diff-filter=M", base]
        if head:
            diff.append("HEAD")
        names = [n.decode() for n in git(*diff).split(b"\0") if n]
    except subprocess.CalledProcessError:
        sys.exit(f"check-line-endings: can't diff against {base}")

    bad = 0
    for name in names:
        old = blob(base, name)
        if head:
            new = blob("HEAD", name)
        else:
            try:
                with open(name, "rb") as f:
                    new = f.read()
            except OSError:
                new = None
        if old is None or new is None or b"\0" in old or b"\0" in new:
            continue

        _, old_crlf = counts(old)
        new_lines, new_crlf = counts(new)
        lost = old_crlf - new_crlf
        gained = new_crlf - old_crlf
        if old_crlf and lost >= MIN_FLIPS and lost * 2 > old_crlf:
            why = "lost most of its CRLF lines"
        elif gained >= MIN_FLIPS and gained * 2 > new_lines:
            why = "more than half its lines became CRLF"
        else:
            continue
        bad += 1
        print(f"{name}: {why}: CRLF lines {old_crlf} in {base}, {new_crlf} now")

    if bad:
        print(f"{bad} file(s) changed line endings; keep each file's endings as they were",
              file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
