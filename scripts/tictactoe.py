#!/usr/bin/env python3
"""Tic-tac-toe played through GitHub issues.

A visitor opens an issue titled "ttt|move|N" (N = 1..9) or "ttt|new".
This script applies the move, lets the bot answer, stores the state in
game/ttt.json and redraws the board inside README.md between the
<!-- TTT:START --> and <!-- TTT:END --> markers.

Inputs come from environment variables (never from shell interpolation):
  ISSUE_TITLE   the issue title
  ISSUE_USER    the login of the issue author
  REPO          owner/repo, used to build the move links
Writes a one-line result to the file named by RESULT_FILE (for the issue
comment).
"""
import json
import os
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

STATE_FILE = Path("game/ttt.json")
README = Path(os.environ.get("README_FILE", "README.md"))
START, END = "<!-- TTT:START -->", "<!-- TTT:END -->"
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
PLAYER, BOT = "X", "O"


def new_state(prev=None):
    stats = (prev or {}).get("stats", {"player": 0, "bot": 0, "draw": 0})
    return {"board": [""] * 9, "status": "playing", "stats": stats, "moves": [], "players": []}


def load():
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text())
    return new_state()


def winner(board):
    for a, b, c in LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    return "draw" if all(board) else None


def bot_move(board):
    free = [i for i in range(9) if not board[i]]
    # win if possible, block if needed, otherwise centre, corners, then edges
    for mark in (BOT, PLAYER):
        for i in free:
            trial = board[:]
            trial[i] = mark
            if winner(trial) == mark:
                return i
    # leave a little room to beat the bot: 25% of the time play a random cell
    if random.random() < 0.25:
        return random.choice(free)
    for group in ([4], [0, 2, 6, 8], [1, 3, 5, 7]):
        options = [i for i in group if i in free]
        if options:
            return random.choice(options)
    return free[0]


def finish(state, result):
    state["status"] = result
    key = {"X": "player", "O": "bot", "draw": "draw"}[result]
    state["stats"][key] += 1


def play(state, cell, user):
    if state["status"] != "playing":
        return "This game is over. Start a new one with the New game link."
    if state["board"][cell]:
        return f"Cell {cell + 1} is already taken. Pick another one."
    state["board"][cell] = PLAYER
    state["moves"].insert(0, {"user": user, "cell": cell + 1})
    state["moves"] = state["moves"][:5]
    if user not in state["players"]:
        state["players"].append(user)
    result = winner(state["board"])
    if result:
        finish(state, result)
        return "You won! 🏆" if result == PLAYER else "It's a draw. 🤝"
    reply = bot_move(state["board"])
    state["board"][reply] = BOT
    result = winner(state["board"])
    if result:
        finish(state, result)
        return f"Bot played {reply + 1} and won. 👾 Try again!" if result == BOT else f"Bot played {reply + 1}. It's a draw. 🤝"
    return f"You played {cell + 1}, bot answered {reply + 1}. Your turn!"


def issue_link(repo, title, label):
    url = f"https://github.com/{repo}/issues/new?title={quote(title)}&body={quote('Just press Submit new issue. The board updates in about a minute.')}"
    return f"[{label}]({url})"


def render(state, repo):
    icons = {"X": "❌", "O": "⭕"}
    rows = []
    for r in range(3):
        cells = []
        for c in range(3):
            i = r * 3 + c
            mark = state["board"][i]
            if mark:
                cells.append(icons[mark])
            elif state["status"] == "playing":
                cells.append(issue_link(repo, f"ttt|move|{i + 1}", "⬛"))
            else:
                cells.append("⬛")
        rows.append("| " + " | ".join(cells) + " |")
    status = {
        "playing": "**Your turn.** Click an empty ⬛ cell to play ❌.",
        "X": "**A visitor beat the bot!** 🏆",
        "O": "**The bot wins this round.** 👾",
        "draw": "**Draw.** 🤝",
    }[state["status"]]
    s = state["stats"]
    moves = ", ".join(f"@{m['user']} → {m['cell']}" for m in state["moves"]) or "no moves yet"
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return "\n".join([
        START,
        "",
        "|   |   |   |",
        "|:-:|:-:|:-:|",
        *rows,
        "",
        status + " " + issue_link(repo, "ttt|new", "🔄 New game"),
        "",
        f"<sub>Scoreboard: visitors {s['player']} · bot {s['bot']} · draws {s['draw']} &nbsp;|&nbsp; last moves: {moves} &nbsp;|&nbsp; updated {updated}</sub>",
        "",
        END,
    ])


def main():
    title = os.environ.get("ISSUE_TITLE", "").strip().lower()
    user = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("ISSUE_USER", "someone"))[:39]
    repo = os.environ["REPO"]
    state = load()

    if title == "ttt|new":
        state = new_state(state)
        message = "New game started. Your move!"
    else:
        m = re.fullmatch(r"ttt\|move\|([1-9])", title)
        if not m:
            message = "Unknown command. Use the links on the profile board."
        else:
            message = play(state, int(m.group(1)) - 1, user)

    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n")

    text = README.read_text()
    if START not in text or END not in text:
        sys.exit("README.md has no TTT markers")
    head, rest = text.split(START, 1)
    _, tail = rest.split(END, 1)
    README.write_text(head + render(state, repo) + tail)

    Path(os.environ.get("RESULT_FILE", "result.txt")).write_text(message + "\n")


if __name__ == "__main__":
    main()
