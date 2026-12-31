#!/bin/bash

input=$(cat)

# ---- basic fields ----
model=$(echo "$input" | jq -r '.model.display_name // "Claude"')
cwd=$(echo "$input" | jq -r '.workspace.current_dir // .cwd // empty')
used=$(echo "$input" | jq -r '.context_window.used_percentage // empty')
cost=$(echo "$input" | jq -r '.cost.total_cost_usd // empty')
added_lines=$(echo "$input" | jq -r '.cost.total_lines_added // empty')
removed_lines=$(echo "$input" | jq -r '.cost.total_lines_removed // empty')

# ---- repo name ----
repo_name=$(echo "$input" | jq -r '.workspace.repo.name // empty')
if [ -z "$repo_name" ] && [ -n "$cwd" ]; then
  repo_name=$(basename "$cwd")
fi

# ---- git branch (skip optional locks, keep it fast) ----
branch=""
if [ -n "$cwd" ]; then
  branch=$(git --git-dir="$cwd/.git" --no-optional-locks branch --show-current 2>/dev/null)
  if [ -z "$branch" ]; then
    branch=$(cd "$cwd" 2>/dev/null && git --no-optional-locks rev-parse --abbrev-ref HEAD 2>/dev/null)
  fi
fi

# ---- colors (24-bit truecolor) ----
RESET='\033[0m'
DIM_GRAY='\033[2;38;2;120;120;120m'
BOLD_YELLOW='\033[1;38;2;255;215;0m'
BOLD_CYAN='\033[1;38;2;0;220;220m'
YELLOW='\033[38;2;230;200;0m'
GREEN='\033[38;2;0;200;80m'
RED='\033[38;2;220;60;40m'
MAGENTA='\033[38;2;220;60;220m'
DARK_GRAY_BG_COLOR='60;60;60'

sep=" ${DIM_GRAY}|${RESET} "

# ---- context usage bar (20 blocks, RGB gradient green -> yellow -> red) ----
bar_width=20
used_int=0
if [ -n "$used" ] && [ "$used" != "null" ]; then
  used_int=$(printf '%.0f' "$used")
fi
[ "$used_int" -gt 100 ] && used_int=100

filled=$(( used_int * bar_width / 100 ))
[ "$filled" -gt "$bar_width" ] && filled=$bar_width
empty=$(( bar_width - filled ))

bar=""
if [ "$filled" -gt 0 ]; then
  for i in $(seq 1 "$filled"); do
    # position 0..1 across the filled portion, mapped across full bar for a smooth gradient
    pos=$(( (i - 1) * 100 / (bar_width - 1) ))
    if [ "$pos" -le 50 ]; then
      # green(0,200,80) -> yellow(220,200,0), t in [0,1] across first half
      t_num=$pos
      t_den=50
      r=$(( 0 + (220 - 0) * t_num / t_den ))
      g=$(( 200 + (200 - 200) * t_num / t_den ))
      b=$(( 80 + (0 - 80) * t_num / t_den ))
    else
      # yellow(220,200,0) -> red(220,40,20), t in [0,1] across second half
      t_num=$(( pos - 50 ))
      t_den=50
      r=$(( 220 + (220 - 220) * t_num / t_den ))
      g=$(( 200 + (40 - 200) * t_num / t_den ))
      b=$(( 0 + (20 - 0) * t_num / t_den ))
    fi
    bar="${bar}\033[38;2;${r};${g};${b}m█"
  done
fi
if [ "$empty" -gt 0 ]; then
  for i in $(seq 1 "$empty"); do
    bar="${bar}\033[38;2;${DARK_GRAY_BG_COLOR}m█"
  done
fi
bar="${bar}${RESET}"

# ---- dynamic emoji + percentage color by usage level ----
if [ "$used_int" -lt 20 ]; then
  usage_emoji="🟢"
  pct_color="$GREEN"
elif [ "$used_int" -lt 70 ]; then
  usage_emoji="⚡"
  pct_color="$YELLOW"
elif [ "$used_int" -lt 90 ]; then
  usage_emoji="🔥"
  pct_color="\033[38;2;255;140;0m"
else
  usage_emoji="🚨"
  pct_color="$RED"
fi

# ---- session cost ----
cost_str=""
if [ -n "$cost" ] && [ "$cost" != "null" ]; then
  cost_str=$(printf '$%.2f' "$cost")
fi

# ---- code velocity (+added / -removed) ----
added_lines=${added_lines:-0}
removed_lines=${removed_lines:-0}
[ "$added_lines" = "null" ] && added_lines=0
[ "$removed_lines" = "null" ] && removed_lines=0

# ---- assemble status line ----
out=""

out="${BOLD_YELLOW}${repo_name}${RESET}"

if [ -n "$branch" ]; then
  out="${out}${sep}${BOLD_CYAN}🌿 (${branch})${RESET}"
fi

out="${out}${sep}${usage_emoji} [$(printf '%b' "$bar")] ${pct_color}${used_int}%${RESET}"

if [ -n "$cost_str" ]; then
  out="${out}${sep}${YELLOW}${cost_str}${RESET}"
fi

out="${out}${sep}${GREEN}+${added_lines}${RESET} ${DIM_GRAY}/${RESET} ${RED}-${removed_lines}${RESET}"

out="${out}${sep}${MAGENTA}🤖 ${model}${RESET}"

printf '%b' "$out"
