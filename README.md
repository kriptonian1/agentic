# agentic

[![skills.sh](https://skills.sh/b/kriptonian1/agentic)](https://skills.sh/kriptonian1/agentic)

My toolbox for Claude Code: skills, agents and software factories, packaged as one plugin.

## Install

Pick one. Using both gives you two copies of every skill.

### As a Claude Code plugin

Installs everything, including agents and hooks when there are some.

```
/plugin marketplace add kriptonian1/agentic
/plugin install kriptonian@kriptonian
```

### With [skills.sh](https://www.skills.sh/docs)

Installs skills only, for Claude Code and other agents. Skill names have no `kriptonian:` prefix.

```
npx skills add kriptonian1/agentic
npx skills add kriptonian1/agentic --skill slim-tests
npx skills update
```

Add `-g` to install for every project instead of the current one.

## Skills

| Skill | What it does |
| --- | --- |
| `/kriptonian:slim-tests` | Finds useless or bloated tests and removes them after you approve |
| `/kriptonian:excalidraw-diagram` | Generates Excalidraw diagrams with checked layouts |
| `/kriptonian:setup` | Merges my personal config into yours, asking first. Claude Code only |

Installing never applies my config. Only running `setup` does. The statusline needs `jq`.

## Layout

- `skills/<name>/SKILL.md`: one folder per skill
- `agents/<name>.md`: subagents, added with the first one
- `factories/`: software factories
- `skills/setup/dotfiles/`: global `CLAUDE.md`, settings and statusline

## Develop

```
claude --plugin-dir .
claude plugin validate .
```

## License

MIT
