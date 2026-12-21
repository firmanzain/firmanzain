"""Guess the number (1..100). Title: guess|try|N."""
from .common import last_moves, remember

KEY = "guess"
NAME = "Guess the number"


def new(prev, rng):
    return {"secret": rng.randint(1, 100), "lo": 1, "hi": 100, "tries": 0, "status": "playing", "moves": [],
            "stats": (prev or {}).get("stats", {"solved": 0, "best": None})}


def act(state, action, arg, user, rng):
    events = []
    if action != "try" or not arg.isdigit() or not 1 <= int(arg) <= 100:
        return "Send a number from 1 to 100, like guess|try|42.", events
    if state["status"] != "playing":
        return "Already solved. Start a new round.", events
    n = int(arg)
    state["tries"] += 1
    if n == state["secret"]:
        state["status"] = "solved"
        s = state["stats"]
        s["solved"] += 1
        s["best"] = state["tries"] if s["best"] is None else min(s["best"], state["tries"])
        remember(state, user, f"🎯 {n}")
        events.append((user, 3, "guessed the number"))
        return f"🎯 {n} is right! Solved in {state['tries']} tries by the community.", events
    if n < state["secret"]:
        state["lo"] = max(state["lo"], n + 1)
        remember(state, user, f"{n} ⬆️")
        return f"{n} is too low. ⬆️", events
    state["hi"] = min(state["hi"], n - 1)
    remember(state, user, f"{n} ⬇️")
    return f"{n} is too high. ⬇️", events


def render(state, ctx):
    lo, hi = state["lo"], state["hi"]
    s = state["stats"]
    best = s["best"] if s["best"] is not None else "-"
    if state["status"] == "solved":
        body = f"🎯 **The number was {state['secret']}!** Found in {state['tries']} tries. {ctx.link('guess|new', '🔄 New round')}"
    else:
        span = hi - lo
        picks = sorted({lo + round(span * k / 4) for k in range(5)})
        buttons = " ".join(ctx.link(f"guess|try|{p}", f"`{p}`") for p in picks)
        filled = round(20 * (lo - 1) / 99), round(20 * (100 - hi) / 99)
        bar = "░" * filled[0] + "█" * max(1, 20 - filled[0] - filled[1]) + "░" * filled[1]
        body = "\n".join([
            f"I'm thinking of a number between **{lo}** and **{hi}**. `{bar}`", "",
            f"Pick one: {buttons}", "",
            f"Or {ctx.link('guess|try|', 'type your own')} (add the number to the issue title, like `guess|try|42`).",
        ])
    return "\n".join([
        body, "",
        f"<sub>Tries this round {state['tries']} · rounds solved {s['solved']} · best {best} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>",
    ])
