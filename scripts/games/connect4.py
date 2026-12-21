"""Connect Four: visitor drops 🔴, bot drops 🟡. Title: c4|drop|N (N = 1..7)."""
from .common import grid_table, last_moves, remember

KEY = "c4"
NAME = "Connect Four"
ROWS, COLS = 6, 7


def new(prev, rng):
    return {"board": [[""] * COLS for _ in range(ROWS)], "status": "playing", "moves": [],
            "stats": (prev or {}).get("stats", {"player": 0, "bot": 0, "draw": 0})}


def drop(board, col, mark):
    for r in range(ROWS - 1, -1, -1):
        if not board[r][col]:
            board[r][col] = mark
            return r
    return None


def undo(board, col):
    for r in range(ROWS):
        if board[r][col]:
            board[r][col] = ""
            return


def wins(board, mark):
    for r in range(ROWS):
        for c in range(COLS):
            for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                if all(0 <= r + k * dr < ROWS and 0 <= c + k * dc < COLS and board[r + k * dr][c + k * dc] == mark
                       for k in range(4)):
                    return True
    return False


def free_cols(board):
    return [c for c in range(COLS) if not board[0][c]]


def bot_move(board, rng):
    cols = free_cols(board)
    for mark in ("Y", "R"):  # win, then block
        for c in cols:
            drop(board, c, mark)
            hit = wins(board, mark)
            undo(board, c)
            if hit:
                return c
    # avoid giving the visitor a winning square right above our piece
    safe = []
    for c in cols:
        drop(board, c, "Y")
        gives = any(_wins_after(board, c2, "R") for c2 in free_cols(board))
        undo(board, c)
        if not gives:
            safe.append(c)
    pool = safe or cols
    if rng.random() < 0.2:
        return rng.choice(pool)
    return min(pool, key=lambda c: (abs(c - 3), rng.random()))


def _wins_after(board, col, mark):
    drop(board, col, mark)
    hit = wins(board, mark)
    undo(board, col)
    return hit


def act(state, action, arg, user, rng):
    events = []
    if action != "drop" or not arg.isdigit() or not 1 <= int(arg) <= COLS:
        return "Unknown move. Use the column links.", events
    if state["status"] != "playing":
        return "This game is over. Start a new one.", events
    col = int(arg) - 1
    b = state["board"]
    if drop(b, col, "R") is None:
        return f"Column {col + 1} is full.", events
    remember(state, user, f"→ col {col + 1}")
    if wins(b, "R"):
        state["status"] = "R"
        state["stats"]["player"] += 1
        events.append((user, 5, "won Connect Four"))
        return "Four in a row! You won! 🏆", events
    if not free_cols(b):
        state["status"] = "draw"
        state["stats"]["draw"] += 1
        return "Board full. Draw. 🤝", events
    reply = bot_move(b, rng)
    drop(b, reply, "Y")
    if wins(b, "Y"):
        state["status"] = "Y"
        state["stats"]["bot"] += 1
        return f"Bot dropped in column {reply + 1} and won. 👾", events
    if not free_cols(b):
        state["status"] = "draw"
        state["stats"]["draw"] += 1
        return "Board full. Draw. 🤝", events
    return f"You dropped in column {col + 1}, bot answered column {reply + 1}.", events


def render(state, ctx):
    icons = {"": "⚫", "R": "🔴", "Y": "🟡"}
    playing = state["status"] == "playing"
    head = [ctx.link(f"c4|drop|{c + 1}", "⬇️") if playing and not state["board"][0][c] else "▪️" for c in range(COLS)]
    rows = [head] + [[icons[x] for x in row] for row in state["board"]]
    status = {"playing": "**Your turn.** Click ⬇️ above a column to drop 🔴.", "R": "**A visitor beat the bot!** 🏆",
              "Y": "**The bot wins this round.** 👾", "draw": "**Draw.** 🤝"}[state["status"]]
    s = state["stats"]
    return "\n".join([
        grid_table(rows), "",
        f"{status} {ctx.link('c4|new', '🔄 New game')}", "",
        f"<sub>Visitors {s['player']} · Bot {s['bot']} · Draws {s['draw']} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>",
    ])
