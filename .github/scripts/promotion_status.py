"""核对当前 PR 的分支和提交与晋级状态一致。"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time


BOT = 359087638


def expected(target, pull):
    base, head = pull["base"], pull["head"]
    if any(row["repo"]["full_name"] != target for row in (base, head)):
        raise ValueError("Pull request repositories do not match.")
    if any(not re.fullmatch("[0-9a-f]{40}", row["sha"]) for row in (base, head)):
        raise ValueError("Invalid pull request revision.")
    context = "private-promotion/main" if base["ref"] == "main" else "private-promotion/integration"
    binding = "\n".join((target, base["ref"], base["sha"], head["ref"], head["sha"])).encode()
    return context, "route-sha256:" + hashlib.sha256(binding).hexdigest()


def approved(rows, context, description):
    # 状态 API 按创建时间倒序返回。只采用晋级 App 对此上下文的最新决定。
    for row in rows:
        creator = row.get("creator") or {}
        if row.get("context") == context and creator.get("id") == BOT and creator.get("type") == "Bot":
            return row.get("state") == "success" and row.get("description") == description
    return False


def main():
    if os.environ["GITHUB_EVENT_NAME"] != "pull_request":
        raise ValueError("A pull request event is required.")
    with Path(os.environ["GITHUB_EVENT_PATH"]).open() as stream:
        pull = json.load(stream)["pull_request"]
    target = os.environ["GITHUB_REPOSITORY"]
    context, description = expected(target, pull)
    endpoint = f"repos/{target}/commits/{pull['head']['sha']}/statuses?per_page=100"
    for attempt in range(12):
        rows = json.loads(subprocess.check_output(["gh", "api", "--paginate", "--slurp", endpoint]))
        if approved((row for page in rows for row in page), context, description):
            return
        if attempt < 11:
            time.sleep(5)
    raise SystemExit("No promotion status matches this pull request and base revision.")


if __name__ == "__main__":
    main()
