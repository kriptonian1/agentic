---
name: setup
description: Install Kriptonian's personal Claude Code config (global CLAUDE.md, settings and statusline) and chosen third-party skills on this machine.
disable-model-invocation: true
---

# Setup

Merge the files in `dotfiles/`, next to this SKILL.md, into the user's Claude config folder: `$CLAUDE_CONFIG_DIR` if
set, otherwise `~/.claude`. Never edit the files in `dotfiles`.

1. **Compare.** Read each source file and its target. The targets are `CLAUDE.md`, `settings.json` and
   `statusline-command.sh`. In `settings.json`, look only at the keys the source has: the rest may hold private values.
2. **Show the plan and stop for a yes.** List what will be added and what will change, with old and new values. Name the
   plugins and marketplaces that would be enabled. Let the user skip any item.
3. **Back up** each existing target you will change to `<file>.bak.<timestamp>`.
4. **Apply** only what was approved:
   - `CLAUDE.md`: append the rules that are missing. Keep everything already there.
   - `settings.json`: merge key by key, and merge `enabledPlugins`, `extraKnownMarketplaces` and `modelSettings` entry by
     entry. Keep every key the source does not have. If the current file is not valid JSON, stop and say so.
   - `statusline-command.sh`: copy it. If the config folder is not `~/.claude`, change the path in the `statusLine`
     command to match.
5. **Verify.** Check that `settings.json` parses with `jq`, and pipe `{}` into the statusline script to check that it runs.
   The statusline needs `jq`; if it is missing, tell the user how to install it.
6. **Offer the third-party skills.** Run `npx -y github:kriptonian1/agentic --list` and show every skill, including which
   are already installed. Ask which to install: all, some, all except a few, or none. Then run the same command with
   `--all`, the chosen names, or `--except` and the names to skip. Always pass one of these, because the menu it shows
   without them needs a real terminal. Never install without an answer.
7. **Report** what changed and where the backups are, and tell the user to restart Claude Code.
