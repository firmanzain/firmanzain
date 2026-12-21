"""Helpers shared by every game."""
from urllib.parse import quote

BODY = "Just press Submit new issue. The board updates in about a minute."


class Ctx:
    """What a game needs to draw itself: move links and extra files."""

    def __init__(self, repo):
        self.repo = repo
        self.assets = {}  # path -> text, written next to the state files

    def link(self, title, label):
        url = f"https://github.com/{self.repo}/issues/new?title={quote(title)}&body={quote(BODY)}"
        return f"[{label}]({url})"


def grid_table(rows):
    """rows: list of lists of cell strings -> markdown table with an empty header."""
    width = len(rows[0])
    lines = ["|" + "   |" * width, "|" + ":-:|" * width]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def last_moves(moves):
    return ", ".join(f"@{m['user']} {m['what']}" for m in moves) or "no moves yet"


def remember(state, user, what, keep=5):
    state.setdefault("moves", []).insert(0, {"user": user, "what": what})
    state["moves"] = state["moves"][:keep]
