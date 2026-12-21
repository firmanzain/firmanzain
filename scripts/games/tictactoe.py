"""Tic-tac-toe: visitor is X, bot is O. Title: ttt|move|N (N = 1..9)."""
from .common import grid_table, last_moves, remember

KEY = "ttt"
NAME = "Tic-tac-toe"
LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def new(prev, rng):
    return {"board": [""] * 9, "status": "playing", "moves": [],
            "stats": (prev or {}).get("stats", {"player": 0, "bot": 0, "draw": 0})}


def winner(b):
    for a, c, d in LINES:
        if b[a] and b[a] == b[c] == b[d]:
            return b[a]
    return "draw" if all(b) else None


def bot_move(b, rng):
    free = [i for i in range(9) if not b[i]]
    for mark in ("O", "X"):  # win, then block
        for i in free:
            t = b[:]
            t[i] = mark
            if winner(t) == mark:
                return i
    if rng.random() < 0.25:  # leave room to beat the bot
        return rng.choice(free)
    for group in ([4], [0, 2, 6, 8], [1, 3, 5, 7]):
        options = [i for i in group if i in free]
        if options:
            return rng.choice(options)


def end(state, result, user, events):
    state["status"] = result
    state["stats"][{"X": "player", "O": "bot", "draw": "draw"}[result]] += 1
    if result == "X":
        events.append((user, 3, "won tic-tac-toe"))
    elif result == "draw":
        events.append((user, 1, "drew tic-tac-toe"))


def act(state, action, arg, user, rng):
    events = []
    if action != "move" or not arg.isdigit() or not 1 <= int(arg) <= 9:
        return "Unknown move. Use the links on the board.", events
    if state["status"] != "playing":
        return "This game is over. Start a new one.", events
    cell = int(arg) - 1
    if state["board"][cell]:
        return f"Cell {cell + 1} is taken. Pick another one.", events
    state["board"][cell] = "X"
    remember(state, user, f"→ {cell + 1}")
    result = winner(state["board"])
    if result:
        end(state, result, user, events)
        return ("You won! 🏆" if result == "X" else "Draw. 🤝"), events
    reply = bot_move(state["board"], rng)
    state["board"][reply] = "O"
    result = winner(state["board"])
    if result:
        end(state, result, user, events)
        return (f"Bot played {reply + 1} and won. 👾" if result == "O" else "Draw. 🤝"), events
    return f"You played {cell + 1}, bot answered {reply + 1}. Your turn!", events


def render(state, ctx):
    icons = {"X": "❌", "O": "⭕"}
    rows = []
    for r in range(3):
        row = []
        for c in range(3):
            i = r * 3 + c
            mark = state["board"][i]
            if mark:
                row.append(icons[mark])
            elif state["status"] == "playing":
                row.append(ctx.link(f"ttt|move|{i + 1}", "⬛"))
            else:
                row.append("⬛")
        rows.append(row)
    status = {"playing": "**Your turn.** Click an empty ⬛ to play ❌.", "X": "**A visitor beat the bot!** 🏆",
              "O": "**The bot wins this round.** 👾", "draw": "**Draw.** 🤝"}[state["status"]]
    s = state["stats"]
    return "\n".join([
        grid_table(rows), "",
        f"{status} {ctx.link('ttt|new', '🔄 New game')}", "",
        f"<sub>Visitors {s['player']} · Bot {s['bot']} · Draws {s['draw']} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>",
    ])
