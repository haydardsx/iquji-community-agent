"""检查进入拉取请求的新增提交身份。"""
import json
import os
from pathlib import Path
import re
import subprocess
from release_branch import release_version

EMAIL = b"community@iqu.lol"


def check(base, head, integrated=False):
    if not all(isinstance(sha, str) and re.fullmatch(r"[a-f0-9]{40}", sha) for sha in (base, head)):
        raise ValueError("Invalid pull request revision.")
    # 基线前的提交与 GitHub 为合并生成的提交分别由历史检查和平台保护规则核对。
    records = subprocess.check_output([
        "git", "--no-replace-objects", "log", "-z", "--format=%ae%x00%ce", base + ".." + head, "--",
    ]).split(b"\0")
    if records == [b""] or records[-1] or len(records) % 2 != 1:
        raise ValueError("Use the project email for both Git identities.")
    for author, committer in zip(records[:-1:2], records[1:-1:2], strict=True):
        # GitHub rebase 合并会给已整合的提交写入平台代收邮箱。
        platform_merge = integrated and (committer == b"noreply@github.com" or
            re.fullmatch(rb"(?:[0-9]+\+)?[A-Za-z0-9-]+@users\.noreply\.github\.com", committer))
        if author != EMAIL or (committer != EMAIL and not platform_merge):
            raise ValueError("Invalid project commit identity.")


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())["pull_request"]
    try:
        integrated = event["base"]["ref"] == "main" and release_version(event["head"]["ref"]) is not None
        check(event["base"]["sha"], event["head"]["sha"], integrated)
    except (ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit("Pull request commit identity verification failed.") from error
