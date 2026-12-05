# IQuji Community Agent

[简体中文](README.zh-CN.md)

IQuji Community Agent is a Rust library and CLI for developers connecting applications or scripts to coding agents already configured on their machine. Check which agents are available, inspect their capabilities, and send prompts through the Agent Client Protocol (ACP) or adapters for Codex CLI and DeepSeek Harness. Adapters that support streaming deliver response updates as they arrive.

```sh
cargo install iquji-community-agent --version 0.3.0 --locked
```

Create `agents.json` from [the example](config.example.json) and set absolute paths for the workspace and the agent executable. On macOS or Linux, restrict access before scanning.

```sh
chmod 600 agents.json
iquji-community-agent --config "$PWD/agents.json" scan
```

To integrate the wire protocol without starting an agent, use [iquji-community-agent-wire](protocol/README.md).

Use the `iquji_shared_agent` module name for the Rust library.

Build and test with Rust 1.97.1 using `cargo test --workspace --locked`. Released under the [MIT License](LICENSE).

## Contributing

For product changes, start from the active `release/X.Y.Z` branch on a purpose-named branch such as `feat/agent-discovery`. Open a pull request to the version branch and wait for its CI checks. Open a second pull request from the version branch to `main` and wait for CI again. Record the version's changes in [CHANGELOG.md](CHANGELOG.md).

Documentation, tests, CI, and repository configuration maintenance can go directly to `main` through a pull request with the required checks. These maintenance merges do not publish a release.

Use a Conventional Commits type followed by `/` and a topic of lowercase ASCII letters and digits separated by single hyphens. The full name is at most 64 characters.

```sh
python3 scripts/check_staged.py --install
```

Stage the intended changes, then commit. The installed hook runs the repository's CI commands in a temporary checkout of the staged snapshot. It builds and inspects both crates on your current system. GitHub Actions runs the same package checks on Linux. You can run `python3 scripts/check_staged.py` directly before committing. If you already have hooks, call this command from `pre-commit` and call `python3 .github/scripts/check_subjects.py --commit-message "$1"` from `commit-msg`.

Use `type(scope): describe the change` for each commit and the pull request title. Supported scopes are `agent`, `cli`, `wire`, `protocol`, `config`, `runtime`, `docs`, `deps`, `release`, `ci`, `test`, and `build`. Reviewed commits use the project maintenance identity `IQuji Community <community@iqu.lol>` for both the author and the committer.
