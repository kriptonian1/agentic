# agentic

My toolbox for Claude Code: skills, agents and software factories, packaged as one plugin.

## Install

```
/plugin marketplace add kriptonian1/agentic
/plugin install kriptonian@kriptonian
```

## Skills

| Skill | What it does |
| --- | --- |
| `/kriptonian:slim-tests` | Finds useless or bloated tests and removes them after you approve |
| `/kriptonian:excalidraw-diagram` | Generates Excalidraw diagrams with checked layouts |
| `/kriptonian:setup` | Merges my personal config from `dotfiles/` into yours, asking first |

Installing the plugin never applies `dotfiles/`. Only `/kriptonian:setup` does. The statusline needs `jq`.

## Layout

- `skills/<name>/SKILL.md`: one folder per skill
- `agents/<name>.md`: subagents, added with the first one
- `factories/`: software factories
- `dotfiles/`: global `CLAUDE.md`, settings and statusline

## Develop

```
claude --plugin-dir .
claude plugin validate .
```

## License

MIT
