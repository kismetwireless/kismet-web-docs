#!/usr/bin/env python3
# Fail if any <code> or <pre> block in the built site holds typographic dashes,
# minus signs, curly quotes or non-breaking spaces: commands copied from the
# docs must paste into a shell as typed.  Usage: check-code-ascii.py public/

import os
import re
import sys

BAD = {
    0x00a0: "no-break space",
    0x2010: "hyphen",
    0x2011: "no-break hyphen",
    0x2012: "figure dash",
    0x2013: "en dash",
    0x2014: "em dash",
    0x2018: "left single quote",
    0x2019: "right single quote",
    0x201c: "left double quote",
    0x201d: "right double quote",
    0x2212: "minus",
}

ENTITY = re.compile(r"&(nbsp|dash|hyphen|ndash|mdash|minus|lsquo|rsquo|ldquo|rdquo|"
                    r"#(?:160|8208|8209|8210|8211|8212|8216|8217|8220|8221|8722)|"
                    r"#x(?:a0|201[0-4]|201[89cd]|2212));", re.I)
BLOCK = re.compile(r"<(code|pre)\b[^>]*>(.*?)</\1>", re.S | re.I)
TAG = re.compile(r"<[^>]+>")


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit("usage: check-code-ascii.py <built site dir>")

    root = sys.argv[1]
    hits = 0

    for dirpath, _, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith(".html"):
                continue

            path = os.path.join(dirpath, name)
            with open(path, encoding="utf-8", errors="replace") as f:
                page = f.read()

            for m in BLOCK.finditer(page):
                body = m.group(2)
                found = {BAD[ord(c)] for c in body if ord(c) in BAD}
                found |= {"&" + e + ";" for e in ENTITY.findall(body)}
                if found:
                    hits += 1
                    text = TAG.sub("", body).strip().replace("\n", " ")
                    print(f"{os.path.relpath(path, root)}: {', '.join(sorted(found))}: {text[:100]}")

    if hits:
        print(f"{hits} code block(s) with typographic characters; type them as plain ASCII", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
