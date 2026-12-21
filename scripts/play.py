#!/usr/bin/env python3
"""Profile arcade: every game is played by opening an issue.

Issue titles look like "<game>|<action>|<arg>", for example "c4|drop|4",
"hang|letter|e" or "<game>|new". This script applies the move, saves the
state in game/<game>.json, redraws the game inside README.md between
<!-- GAME:<game>:START --> and <!-- GAME:<game>:END -->, and updates the
leaderboard between <!-- GAME:leaderboard:START/END -->.

Inputs come from environment variables, never from shell interpolation:
  ISSUE_TITLE, ISSUE_USER, REPO, RESULT_FILE, README_FILE (optional),
  GAME_DIR (optional, default "game"), GAME_SEED (optional, for tests).
  RENDER_ALL=1 redraws every game without playing (used to seed the README).
"""
import json
import os
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from games import chess_game, connect4, dungeon, guess, hangman, minesweeper, tictactoe  # noqa: E402
from games.common import Ctx  # noqa: E402

GAMES = {g.KEY: g for g in (tictactoe, connect4, minesweeper, guess, hangman, chess_game, dungeon)}
GAME_DIR = Path(os.environ.get("GAME_DIR", "game"))
README = Path(os.environ.get("README_FILE", "README.md"))
BOARD = GAME_DIR / "leaderboard.json"


def load(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")


def splice(text, key, body):
    start, end = f"<!-- GAME:{key}:START -->", f"<!-- GAME:{key}:END -->"
    if start not in text or end not in text:
        return text
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    return f"{head}{start}\n\n{body}\n\n{end}{tail}"


def render_leaderboard(board):
    top = sorted(board.items(), key=lambda kv: (-kv[1]["points"], -kv[1]["moves"], kv[0]))[:10]
    if not top:
        return "No players yet. Be the first! 🕹️"
    medals = ["🥇", "🥈", "🥉"]
    lines = ["| RANK | PLAYER | PTS | MOVES | LAST HIGHLIGHT |", "|:-:|:--|:-:|:-:|:--|"]
    for i, (user, row) in enumerate(top):
        rank = medals[i] if i < 3 else f"{i + 1}TH"
        lines.append(f"| {rank} | [@{user}](https://github.com/{user}) | {row['points']} | {row['moves']} | {row.get('last', '')} |")
    return "\n".join(lines)


def state_of(game, rng):
    return load(GAME_DIR / f"{game.KEY}.json", None) or game.new(None, rng)


def main():
    seed = os.environ.get("GAME_SEED")
    rng = random.Random(int(seed)) if seed else random.Random()
    repo = os.environ["REPO"]
    ctx = Ctx(repo)
    leaderboard = load(BOARD, {})
    states = {}
    message = ""

    if os.environ.get("RENDER_ALL") == "1":
        states = {k: state_of(g, rng) for k, g in GAMES.items()}
    else:
        title = os.environ.get("ISSUE_TITLE", "").strip()
        user = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("ISSUE_USER", "someone"))[:39] or "someone"
        parts = title.split("|")
        key = parts[0].strip().lower()
        action = parts[1].strip().lower() if len(parts) > 1 else ""
        arg = parts[2].strip() if len(parts) > 2 else ""
        game = GAMES.get(key)
        if game is None:
            message = "Unknown game. Use the links on the profile."
        else:
            state = state_of(game, rng)
            if action == "new":
                state = game.new(state, rng)
                message = f"New {game.NAME} started. Your move!"
                events = []
            else:
                message, events = game.act(state, action, arg[:20], user, rng)
            states[key] = state
            row = leaderboard.setdefault(user, {"points": 0, "moves": 0})
            row["moves"] += 1
            for who, pts, label in events:
                r = leaderboard.setdefault(who, {"points": 0, "moves": 0})
                r["points"] += pts
                r["last"] = f"{label} (+{pts})"
            save(BOARD, leaderboard)

    text = README.read_text()
    for key, state in states.items():
        save(GAME_DIR / f"{key}.json", state)
        text = splice(text, key, GAMES[key].render(state, ctx))
    text = splice(text, "leaderboard", render_leaderboard(leaderboard))
    README.write_text(text)
    for path, content in ctx.assets.items():
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(content)

    if message:
        Path(os.environ.get("RESULT_FILE", "result.txt")).write_text(message + "\n")


if __name__ == "__main__":
    main()
