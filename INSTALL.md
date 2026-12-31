# Install Cornea

Cornea is a folder of Markdown and shell recipes. There is no CLI, package,
daemon, MCP server, or vendor lock-in. Any agent that can read files and run
shell commands can use it.

## 1. What the agent needs

| Capability | Why | If missing |
|---|---|---|
| Read files | `SKILL.md` is the whole method | an agent that cannot read cannot use it |
| Run shell commands | ffmpeg, Arteria, blood-browser, jq | it can read the recipes but cannot execute them |
| Network | fetch licensed footage, music, effects | draw and measure from local files only |
| `bash` | the recipes are POSIX shell | on Windows use WSL or Git Bash |

## 2. Tools

| Tool | Job | Check | Install |
|---|---|---|---|
| `ffmpeg` / `ffprobe` | read, cut, measure, mux | `ffmpeg -version` | <https://ffmpeg.org/download.html> |
| `arteria` | draw the scene | `arteria help` | <https://github.com/regueiroangel/arteria> |
| `blood-browser` | find licensed media | `blood-browser --version` | <https://github.com/context-dot-dev/blood-browser/releases> |
| `jq` | audit the asset ledger | `jq --version` | <https://jqlang.github.io/jq/download/> |
| `git`, `curl` | clone and fetch | `git --version` | system package manager |
| `gh` (optional) | check release tags | `gh --version` | <https://cli.github.com> |
| `videomd` (optional) | validate a VIDEO.md package | `uv run --with videomd videomd --help` | <https://github.com/videomd/videomd> |

blood-browser ships often. **Check the latest release before browsing** — the
exact download, checksum and install steps are at the top of `SKILL.md`.

## 3. Get the files

```sh
git clone https://github.com/maulanashalihin/cornea.git
cd cornea
```

Pin a release if you want reproducibility:

```sh
git tag --list 'v*' | tail -5
git checkout v1.4.0
```

There is no build step.

## 4. Wire it into an agent

### A. Agents that load `SKILL.md` from a skills directory

Symlink the repo (updates follow `git pull`):

```sh
# OpenCode
mkdir -p "$HOME/.config/opencode/skills"
ln -sfn "$PWD" "$HOME/.config/opencode/skills/cornea"

# Claude Code and other agents that use ~/.claude/skills
mkdir -p "$HOME/.claude/skills"
ln -sfn "$PWD" "$HOME/.claude/skills/cornea"
```

Project-local, when the agent reads `.claude/skills/` from the project. Run
this from the project root, not from the Cornea clone:

```sh
CORNEA=/absolute/path/to/cornea
mkdir -p .claude/skills
ln -sfn "$CORNEA" .claude/skills/cornea
```

If symlinks are not supported, copy the folder instead and re-copy after
updates.

### B. Agents without a skills directory

Vendor the repo and point the agent's instruction file at it. Put this in
`AGENTS.md`, `CLAUDE.md`, `.cursor/rules`, or the system prompt:

```md
## Video reverse engineering

When the task is to read, remake or redesign a video, read
`vendor/cornea/SKILL.md` and follow it. Use `vendor/cornea/SOURCES.md` for
licensed media pools and `vendor/cornea/LESSONS.md` for delivery checks.
```

Adjust `vendor/cornea` to wherever the folder sits.

### C. One-off use

Attach or paste `SKILL.md` and say:

> Follow this skill. Start by reading the source video, then draw the remake.

The agent still needs the tools from section 2.

## 5. Verify the install

```sh
cd cornea
head -20 SKILL.md
bash examples/demo/run.sh
```

The demo should print cuts at 1.2s and 2.4s, mean SSIM around 0.9984, and equal
durations. If it does, ffmpeg and Arteria are wired correctly. The demo does not
need network or blood-browser.

## 6. Update

```sh
git -C /path/to/cornea pull --ff-only
gh release view -R maulanashalihin/cornea --json tagName --jq .tagName
```

If you pinned a tag, check out the new one explicitly
(`git -C /path/to/cornea checkout vX.Y.Z`).

Check blood-browser separately:

```sh
gh release view -R context-dot-dev/blood-browser --json tagName --jq .tagName
blood-browser --version
```

## 7. Uninstall

Remove the symlink or the folder:

```sh
rm "$HOME/.config/opencode/skills/cornea"   # or ~/.claude/skills/cornea
rm -rf /path/to/cornea
```

Nothing else is installed. Cornea writes only in the project you point it at
(`work/`, `assets/`, `out/`); it does not keep global state.

## What "installed" means

The agent has three things:

1. a path to `SKILL.md`;
2. the tools in section 2 on `PATH`;
3. a project directory where the video, assets and output live.

That is the whole contract. The same folder works in OpenCode, Claude Code,
Codex, Cursor, Windsurf, Aider, a custom agent, or a plain shell session.
