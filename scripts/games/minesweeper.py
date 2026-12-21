"""Community Minesweeper: everyone clears the same board. Title: ms|open|N (N = 1..64)."""
from .common import grid_table, last_moves, remember

KEY = "ms"
NAME = "Minesweeper"
SIZE, MINES = 8, 10
NUMBERS = ["⬜", "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣"]


def new(prev, rng):
    return {"mines": [], "opened": [], "hit": None, "status": "playing", "moves": [], "helpers": {},
            "stats": (prev or {}).get("stats", {"cleared": 0, "exploded": 0})}


def neighbours(i):
    r, c = divmod(i, SIZE)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if (dr or dc) and 0 <= r + dr < SIZE and 0 <= c + dc < SIZE:
                yield (r + dr) * SIZE + c + dc


def count(state, i):
    return sum(1 for n in neighbours(i) if n in state["mines"])


def act(state, action, arg, user, rng):
    events = []
    if action != "open" or not arg.isdigit() or not 1 <= int(arg) <= SIZE * SIZE:
        return "Unknown move. Use the links on the board.", events
    if state["status"] != "playing":
        return "This board is finished. Start a new one.", events
    cell = int(arg) - 1
    if cell in state["opened"]:
        return "That cell is already open.", events
    if not state["mines"]:  # first click is always safe
        safe = {cell, *neighbours(cell)}
        state["mines"] = rng.sample([i for i in range(SIZE * SIZE) if i not in safe], MINES)
    r, c = divmod(cell, SIZE)
    remember(state, user, f"→ {chr(65 + c)}{r + 1}")
    if cell in state["mines"]:
        state["status"] = "lost"
        state["hit"] = cell
        state["stats"]["exploded"] += 1
        return "💥 BOOM. That was a mine. The board resets with New game.", events
    before = len(state["opened"])
    stack, opened = [cell], set(state["opened"])
    while stack:
        i = stack.pop()
        if i in opened:
            continue
        opened.add(i)
        if count(state, i) == 0:
            stack.extend(n for n in neighbours(i) if n not in opened)
    state["opened"] = sorted(opened)
    gained = len(opened) - before
    state["helpers"][user] = state["helpers"].get(user, 0) + gained
    if len(opened) == SIZE * SIZE - MINES:
        state["status"] = "won"
        state["stats"]["cleared"] += 1
        for helper in state["helpers"]:
            events.append((helper, 2, "helped clear Minesweeper"))
        events.append((user, 3, "finished Minesweeper"))
        return "🏆 Board cleared! Everyone who helped gets points.", events
    return f"Safe! {gained} cell(s) opened.", events


def render(state, ctx):
    rows = [["↘️"] + [f"**{chr(65 + c)}**" for c in range(SIZE)]]
    done = state["status"] != "playing"
    for r in range(SIZE):
        row = [f"**{r + 1}**"]
        for c in range(SIZE):
            i = r * SIZE + c
            if i == state["hit"]:
                row.append("💥")
            elif done and i in state["mines"]:
                row.append("💣")
            elif i in state["opened"]:
                row.append(NUMBERS[count(state, i)])
            elif done:
                row.append("🟦")
            else:
                row.append(ctx.link(f"ms|open|{i + 1}", "🟦"))
        rows.append(row)
    status = {"playing": f"**Open a 🟦 cell.** {MINES} mines are hidden. The first click is always safe.",
              "won": "**Cleared!** 🏆", "lost": "**BOOM.** 💥 Someone found a mine."}[state["status"]]
    top = sorted(state["helpers"].items(), key=lambda kv: -kv[1])[:3]
    helpers = ", ".join(f"@{u} ({n})" for u, n in top) or "nobody yet"
    s = state["stats"]
    return "\n".join([
        grid_table(rows), "",
        f"{status} {ctx.link('ms|new', '🔄 New board')}", "",
        f"<sub>Boards cleared {s['cleared']} · exploded {s['exploded']} &nbsp;|&nbsp; top sweepers: {helpers} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>",
    ])
