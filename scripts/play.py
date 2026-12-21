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
TOTALS = GAME_DIR / "totals.json"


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


def stat_line(key, s):
    """One row per game: (visitor wins, bot wins, draws or record)."""
    if key in ("ttt", "c4"):
        return s["player"], s["bot"], f"{s['draw']} draws"
    if key == "chess":
        return s["white"], s["black"], f"{s['draw']} draws"
    if key == "ms":
        return s["cleared"], s["exploded"], "boards cleared vs exploded"
    if key == "hang":
        return s["solved"], s["hanged"], "words solved vs lost"
    if key == "guess":
        best = s["best"] if s["best"] is not None else "-"
        return s["solved"], 0, f"best round: {best} tries"
    if key == "dungeon":
        return s["runs"], 0, f"deepest level: {s['best_level']}"
    return 0, 0, ""


def render_stats(all_states, leaderboard, totals):
    moves = sum(r["moves"] for r in leaderboard.values())
    points = sum(r["points"] for r in leaderboard.values())
    wins = sum(stat_line(k, s["stats"])[0] for k, s in all_states.items() if k not in ("dungeon",))
    favourite = max(totals.items(), key=lambda kv: kv[1])[0] if totals else None
    head = (f"| 🕹️ MOVES | 👥 PLAYERS | ⭐ POINTS | 🏆 VISITOR WINS | 🔥 MOST PLAYED |\n|:-:|:-:|:-:|:-:|:-:|\n"
            f"| **{moves}** | **{len(leaderboard)}** | **{points}** | **{wins}** | **{GAMES[favourite].NAME if favourite else '-'}** |")
    lines = [head, "", "| CABINET | PLAYS | 🟢 VISITORS | 🔴 BOT | NOTES |", "|:--|:-:|:-:|:-:|:--|"]
    for key, game in GAMES.items():
        good, bad, note = stat_line(key, all_states[key]["stats"])
        if key == "dungeon":
            good, bad, note = "-", "-", f"deepest level {all_states[key]['stats']['best_level']}, {good} runs ended"
        elif key == "guess":
            bad = "-"
        lines.append(f"| {game.NAME} | {totals.get(key, 0)} | {good} | {bad} | {note} |")
    return "\n".join(lines)


def state_of(game, rng):
    return load(GAME_DIR / f"{game.KEY}.json", None) or game.new(None, rng)


def main():
    seed = os.environ.get("GAME_SEED")
    rng = random.Random(int(seed)) if seed else random.Random()
    repo = os.environ["REPO"]
    ctx = Ctx(repo)
    leaderboard = load(BOARD, {})
    totals = load(TOTALS, {})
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
            totals[key] = totals.get(key, 0) + 1
            save(TOTALS, totals)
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
    all_states = {k: states.get(k) or state_of(g, rng) for k, g in GAMES.items()}
    text = splice(text, "stats", render_stats(all_states, leaderboard, totals))
    README.write_text(text)
    for path, content in ctx.assets.items():
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(content)

    if message:
        Path(os.environ.get("RESULT_FILE", "result.txt")).write_text(message + "\n")


if __name__ == "__main__":
    main()
