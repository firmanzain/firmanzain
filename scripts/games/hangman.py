"""Tech word hangman. Title: hang|letter|X."""
from .common import last_moves, remember

KEY = "hang"
NAME = "Hangman"
LIVES = 6
WORDS = [
    "GOROUTINE", "KUBERNETES", "AGENTIC", "MICROSERVICE", "IDEMPOTENT", "WEBHOOK", "PROMPT", "EMBEDDING",
    "CONTAINER", "PIPELINE", "REDIS", "POSTGRES", "LARAVEL", "TYPESCRIPT", "MIDDLEWARE", "CHANNEL",
    "PAYMENT", "LATENCY", "TOKENIZER", "CONCURRENCY", "DEPLOYMENT", "REFACTOR", "MUTEX", "RUNTIME",
]


def new(prev, rng):
    prev = prev or {}
    choices = [w for w in WORDS if w != prev.get("word")]
    return {"word": rng.choice(choices), "guessed": [], "misses": 0, "status": "playing", "moves": [],
            "stats": prev.get("stats", {"solved": 0, "hanged": 0})}


def act(state, action, arg, user, rng):
    events = []
    letter = arg.upper()
    if action != "letter" or len(letter) != 1 or not letter.isalpha() or not letter.isascii():
        return "Pick a letter from the keyboard.", events
    if state["status"] != "playing":
        return "This word is finished. Start a new one.", events
    if letter in state["guessed"]:
        return f"{letter} was already tried.", events
    state["guessed"].append(letter)
    if letter in state["word"]:
        remember(state, user, f"{letter} ✅")
        if all(ch in state["guessed"] for ch in state["word"]):
            state["status"] = "solved"
            state["stats"]["solved"] += 1
            events.append((user, 3, "solved Hangman"))
            return f"✅ {letter} completes the word **{state['word']}**! 🏆", events
        return f"✅ {letter} is in the word.", events
    state["misses"] += 1
    remember(state, user, f"{letter} ❌")
    if state["misses"] >= LIVES:
        state["status"] = "hanged"
        state["stats"]["hanged"] += 1
        return f"❌ No {letter}. Out of lives. The word was **{state['word']}**.", events
    return f"❌ No {letter}. {LIVES - state['misses']} lives left.", events


def render(state, ctx):
    shown = " ".join(ch if ch in state["guessed"] or state["status"] != "playing" else "_" for ch in state["word"])
    hearts = "❤️" * (LIVES - state["misses"]) + "🖤" * state["misses"]
    keys = []
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if ch in state["guessed"]:
            keys.append(f"~~{ch}~~")
        elif state["status"] == "playing":
            keys.append(ctx.link(f"hang|letter|{ch}", f"**{ch}**"))
        else:
            keys.append(ch)
    status = {"playing": "Guess the tech word, one letter at a time.", "solved": "**Solved!** 🏆",
              "hanged": "**Out of lives.** 💀"}[state["status"]]
    s = state["stats"]
    return "\n".join([
        f"<h3><code>{shown}</code></h3>", "",
        f"Lives: {hearts} &nbsp; {status} {ctx.link('hang|new', '🔄 New word')}", "",
        " · ".join(keys[:13]) + "<br/>", " · ".join(keys[13:]), "",
        f"<sub>Words solved {s['solved']} · lost {s['hanged']} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>",
    ])
