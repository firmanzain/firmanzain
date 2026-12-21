"""Community dungeon crawler. Title: dungeon|go|up|down|left|right."""
from collections import deque

from .common import grid_table, last_moves, remember

KEY = "dungeon"
NAME = "Dungeon"
W, H = 11, 7
HEARTS, COINS, MONSTERS = 3, 4, 2
DIRS = {"up": (-1, 0), "down": (1, 0), "left": (0, -1), "right": (0, 1)}


def build_level(level, rng):
    """Random map where the player can reach every coin and the door."""
    while True:
        walls = {(r, c) for r in range(H) for c in range(W) if r in (0, H - 1) or c in (0, W - 1)}
        inner = [(r, c) for r in range(1, H - 1) for c in range(1, W - 1)]
        walls |= set(rng.sample(inner, 8 + min(level, 6)))
        free = [p for p in inner if p not in walls]
        rng.shuffle(free)
        player, door = free[0], free[1]
        coins = free[2:2 + COINS]
        monsters = free[2 + COINS:2 + COINS + min(MONSTERS + level // 3, 4)]
        seen, todo = {player}, deque([player])
        while todo:
            r, c = todo.popleft()
            for dr, dc in DIRS.values():
                n = (r + dr, c + dc)
                if n not in walls and n not in seen:
                    seen.add(n)
                    todo.append(n)
        if door in seen and all(c in seen for c in coins):
            return {"walls": sorted(walls), "player": player, "door": door, "coins": coins, "monsters": monsters}


def new(prev, rng):
    prev = prev or {}
    return {"level": 1, "hearts": HEARTS, "gold": 0, "status": "playing", "moves": [], "map": build_level(1, rng),
            "stats": prev.get("stats", {"best_level": 1, "runs": 0})}


def as_tuples(m):
    m["walls"] = {tuple(x) for x in m["walls"]}
    m["player"] = tuple(m["player"])
    m["door"] = tuple(m["door"])
    m["coins"] = [tuple(x) for x in m["coins"]]
    m["monsters"] = [tuple(x) for x in m["monsters"]]
    return m


def as_lists(m):
    return {"walls": sorted(list(x) for x in m["walls"]), "player": list(m["player"]), "door": list(m["door"]),
            "coins": [list(x) for x in m["coins"]], "monsters": [list(x) for x in m["monsters"]]}


def act(state, action, arg, user, rng):
    events = []
    if action != "go" or arg not in DIRS:
        return "Use the arrow links to move.", events
    if state["status"] != "playing":
        return "This run is over. Start a new one.", events
    m = as_tuples(state["map"])
    dr, dc = DIRS[arg]
    target = (m["player"][0] + dr, m["player"][1] + dc)
    remember(state, user, {"up": "⬆️", "down": "⬇️", "left": "⬅️", "right": "➡️"}[arg])
    notes = []
    if target in m["walls"]:
        notes.append("Bonk. A wall. 🧱")
    elif target == m["door"] and m["coins"]:
        notes.append(f"The door is locked. Collect {len(m['coins'])} more coin(s) first. 🔒")
    else:
        m["player"] = target
        if target in m["coins"]:
            m["coins"].remove(target)
            state["gold"] += 1
            events.append((user, 1, "found a coin in the dungeon"))
            notes.append("You found a coin! 🪙")
        if target == m["door"]:
            state["level"] += 1
            st = state["stats"]
            st["best_level"] = max(st["best_level"], state["level"])
            events.append((user, 3, f"opened the door to level {state['level']}"))
            state["map"] = as_lists(build_level(state["level"], rng))
            return f"🚪 Door opened! Welcome to level {state['level']}.", events
        if target in m["monsters"]:
            state["hearts"] -= 1
            notes.append("You walked into a monster! 💔")
    # monsters wander one step onto plain floor
    blocked = m["walls"] | set(m["coins"]) | {m["door"]}
    moved = []
    for mon in m["monsters"]:
        options = [(mon[0] + a, mon[1] + b) for a, b in DIRS.values()]
        options = [o for o in options if o not in blocked and o not in moved]
        nxt = rng.choice(options + [mon]) if options else mon
        moved.append(nxt)
        if nxt == m["player"] and mon != m["player"]:
            state["hearts"] -= 1
            notes.append("A monster bit you! 💔")
    m["monsters"] = moved
    state["map"] = as_lists(m)
    if state["hearts"] <= 0:
        state["status"] = "dead"
        state["stats"]["runs"] += 1
        notes.append(f"☠️ Game over on level {state['level']}.")
    return " ".join(notes) or "You take a step into the dark.", events


def render(state, ctx):
    m = as_tuples(dict(state["map"]))
    rows = []
    for r in range(H):
        row = []
        for c in range(W):
            p = (r, c)
            if p == m["player"]:
                row.append("💀" if state["status"] == "dead" else "🧙")
            elif p in m["monsters"]:
                row.append("👾")
            elif p in m["walls"]:
                row.append("🧱")
            elif p in m["coins"]:
                row.append("🪙")
            elif p == m["door"]:
                row.append("🔒" if m["coins"] else "🚪")
            else:
                row.append("⬛")
        rows.append(row)
    if state["status"] == "playing":
        pad = "▪️"
        controls = grid_table([
            [pad, ctx.link("dungeon|go|up", "⬆️"), pad],
            [ctx.link("dungeon|go|left", "⬅️"), "🧙", ctx.link("dungeon|go|right", "➡️")],
            [pad, ctx.link("dungeon|go|down", "⬇️"), pad],
        ])
        status = "Collect every 🪙 to unlock the door, then walk through it. Avoid the 👾."
    else:
        controls = ""
        status = f"**☠️ The party fell on level {state['level']}.**"
    hearts = "❤️" * max(state["hearts"], 0) + "🖤" * (HEARTS - max(state["hearts"], 0))
    s = state["stats"]
    return "\n".join([
        f"**Level {state['level']}** &nbsp; {hearts} &nbsp; 🪙 {state['gold']}", "",
        "<br/>".join("".join(row) for row in rows), "",
        controls, "",
        f"{status} {ctx.link('dungeon|new', '🔄 New run')}", "",
        f"<sub>Best level {s['best_level']} · runs ended {s['runs']} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>",
    ])
