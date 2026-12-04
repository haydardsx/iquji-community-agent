"""从 CHANGELOG.md 读取指定版本的发行说明。"""

from pathlib import Path
import re
import sys


def release_notes(changelog, tag):
    match = re.fullmatch(r"v((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))", tag)
    if not match:
        raise ValueError("Expected a stable version tag")
    version = re.escape(match[1])
    heading = re.compile(rf"^## (?:\[{version}\]|{version})(?: - [0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})?[ \t]*$")
    lines = changelog.read_text(encoding="utf-8").splitlines()
    matches = [index for index, line in enumerate(lines) if heading.fullmatch(line)]
    if len(matches) != 1:
        raise ValueError(f"Expected one changelog heading for {tag}")
    start = matches[0] + 1
    end = next((index for index in range(start, len(lines)) if lines[index].startswith("## ")), len(lines))
    result = "\n".join(lines[start:end]).strip()
    if not result:
        raise ValueError(f"Missing changelog notes for {tag}")
    return result + "\n"


if __name__ == "__main__":
    print(release_notes(Path("CHANGELOG.md"), sys.argv[1]), end="")
