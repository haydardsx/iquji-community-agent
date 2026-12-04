"""核对拉取请求的目标分支和发布提交的来源。"""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path


VERSION = r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)"
PURPOSE = r"(?:feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)/[a-z0-9]+(?:-[a-z0-9]+)*"
GOVERNANCE = {
    ".gitignore", ".gitattributes", ".editorconfig", ".github/CODEOWNERS",
    "scripts/check_staged.py", "scripts/test_check_staged.py",
    "scripts/auto_release.py", "scripts/test_auto_release.py",
}


def release_version(branch):
    match = re.fullmatch("release/(" + VERSION + ")", branch)
    return match[1] if match else None


def development(branch):
    return len(branch) <= 64 and re.fullmatch(PURPOSE, branch) is not None


def maintenance(base, head):
    # 关闭重命名检测，两端路径都会进入分类。文档必须是普通文件。
    changes = subprocess.check_output([
        "git", "diff", "--no-renames", "--raw", "-z", base + "..." + head, "--",
    ]).split(b"\0")
    if len(changes) < 3 or changes.pop() != b"":
        return False
    fields = iter(changes)
    for header, filename in zip(fields, fields, strict=True):
        before, after, *_ = header.lstrip(b":").split()
        if not {before, after} <= {b"100644", b"100755", b"000000"}:
            return False
        path = filename.decode("utf-8")
        test = (
            path.startswith(("test/", "tests/")) or
            re.search(r"(?:^|/)(?:test_[^/]+\.py|[^/]+(?:\.test\.[^/]+|_test\.go))$", path)
        )
        if path not in GOVERNANCE and not (test or
            path.endswith(".md") and ("/" not in path or path.startswith("docs/"))
            or path.startswith(".github/scripts/") and path.endswith(".py")
            or path.startswith(".github/workflows/") and path.endswith((".yml", ".yaml"))
        ):
            return False
    return True


def api(path, pages=False):
    args = ["gh", "api"]
    if pages:
        args += ["--paginate", "--slurp"]
    data = json.loads(subprocess.check_output([*args, "repos/" + os.environ["GITHUB_REPOSITORY"] + "/" + path]))
    return [item for page in data for item in page] if pages else data


def merged_release(revision, version):
    if not re.fullmatch("[a-f0-9]{40}", revision) or not re.fullmatch(VERSION, version):
        raise ValueError("Invalid release revision or version.")
    repository = os.environ["GITHUB_REPOSITORY"]
    branch = "release/" + version
    pulls = api("commits/" + revision + "/pulls?per_page=100", pages=True)
    matches = [pr for pr in pulls if pr.get("merged_at") and pr["merge_commit_sha"] == revision
               and pr["base"]["repo"]["full_name"] == repository and pr["base"]["ref"] == "main"
               and (pr["head"].get("repo") or {}).get("full_name") == repository and pr["head"]["ref"] == branch]
    if not matches:
        return False
    tip = api("git/ref/heads/" + branch)["object"]
    return len(matches) == 1 and tip["type"] == "commit" and tip["sha"] == matches[0]["head"]["sha"]


def validate_pull(pull, repository):
    head, base = pull["head"], pull["base"]
    if (head.get("repo") or {}).get("full_name") != repository or base["repo"]["full_name"] != repository:
        raise ValueError("Release changes require a same-repository branch.")
    if not all(re.fullmatch("[a-f0-9]{40}", ref["sha"]) for ref in (base, head)):
        raise ValueError("Invalid pull request revision.")
    version = release_version(head["ref"])
    if version and base["ref"] == "main":
        check_version(version)
        return
    if not development(head["ref"]):
        raise ValueError("Use a development branch or a versioned release branch.")
    if release_version(base["ref"]):
        # 已合入主线的版本分支只用于追溯。
        owner = repository.split("/")[0]
        pulls = api("pulls?state=closed&base=main&head=" + owner + ":" + base["ref"] + "&per_page=100", pages=True)
        if any(pr.get("merged_at") and (pr["head"].get("repo") or {}).get("full_name") == repository
               and pr["head"]["ref"] == base["ref"] for pr in pulls):
            raise ValueError("The release branch is already merged.")
        return
    if base["ref"] != "main" or not maintenance(base["sha"], head["sha"]):
        raise ValueError("Product changes require a versioned release branch.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["pull", "verify"])
    parser.add_argument("tag", nargs="?")
    parser.add_argument("revision", nargs="?")
    args = parser.parse_args()
    if args.operation == "pull":
        pull = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())["pull_request"]
        validate_pull(pull, os.environ["GITHUB_REPOSITORY"])
    elif not args.tag or not args.tag.startswith("v") or not merged_release(args.revision or "", args.tag[1:]):
        raise SystemExit("The tag requires the exact merge of the matching release branch.")


def check_version(version):
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    from release_version import package_version
    if package_version(Path(".")) != version:
        raise ValueError("Crate versions must match the release branch.")


if __name__ == "__main__":
    main()
