"""Community chess: visitors play white, the bot plays black. Title: chess|move|e2e4 (UCI)."""
import chess
import chess.svg

from .common import last_moves, remember

KEY = "chess"
NAME = "Chess"
SVG = "game/chess.svg"
VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
GLYPH = {chess.KING: "♔", chess.QUEEN: "♕", chess.ROOK: "♖", chess.BISHOP: "♗", chess.KNIGHT: "♘", chess.PAWN: "♙"}


def new(prev, rng):
    return {"fen": chess.STARTING_FEN, "last": None, "status": "playing", "moves": [], "ply": 0,
            "stats": (prev or {}).get("stats", {"white": 0, "black": 0, "draw": 0})}


def score(board, move, rng):
    """Very small greedy bot: mate > captures > safety > checks, with a little noise."""
    s = rng.random() * 0.5
    victim = board.piece_at(move.to_square)
    mover = board.piece_at(move.from_square)
    if victim:
        s += VALUE[victim.piece_type] * 10
    board.push(move)
    if board.is_checkmate():
        board.pop()
        return 10_000
    if board.is_check():
        s += 2
    if board.is_attacked_by(chess.WHITE, move.to_square) and not board.is_attacked_by(chess.BLACK, move.to_square):
        s -= VALUE[mover.piece_type] * 9
    board.pop()
    return s


def finish(state, board, user, events):
    outcome = board.outcome(claim_draw=True)
    if outcome is None:
        return None
    if outcome.winner is chess.WHITE:
        state["status"] = "white"
        state["stats"]["white"] += 1
        events.append((user, 10, "checkmated the chess bot"))
        return "Checkmate! Visitors win! 🏆"
    if outcome.winner is chess.BLACK:
        state["status"] = "black"
        state["stats"]["black"] += 1
        return "Checkmate. The bot wins. 👾"
    state["status"] = "draw"
    state["stats"]["draw"] += 1
    events.append((user, 3, "drew a chess game"))
    return f"Draw ({outcome.termination.name.lower().replace('_', ' ')}). 🤝"


def act(state, action, arg, user, rng):
    events = []
    if state["status"] != "playing":
        return "This game is over. Start a new one.", events
    board = chess.Board(state["fen"])
    try:
        move = chess.Move.from_uci(arg.lower())
    except ValueError:
        move = None
    if action != "move" or move is None or move not in board.legal_moves:
        return "That move is not legal here. Use the move links.", events
    san = board.san(move)
    board.push(move)
    remember(state, user, san)
    state["ply"] += 1
    done = finish(state, board, user, events)
    if done:
        state.update(fen=board.fen(), last=move.uci())
        return f"You played {san}. {done}", events
    reply = max(board.legal_moves, key=lambda m: score(board, m, rng))
    reply_san = board.san(reply)
    board.push(reply)
    state["ply"] += 1
    state.update(fen=board.fen(), last=reply.uci())
    done = finish(state, board, user, events)
    return f"You played {san}, bot answered {reply_san}. {done or 'Your move!'}", events


def render(state, ctx):
    board = chess.Board(state["fen"])
    last = chess.Move.from_uci(state["last"]) if state["last"] else None
    check = board.king(board.turn) if board.is_check() else None
    ctx.assets[SVG] = chess.svg.board(board, lastmove=last, check=check, size=360,
                                      colors={"square light": "#f0d9b5", "square dark": "#b58863"})
    lines = [f'<img src="{SVG}" width="360" alt="chess board" />', ""]
    if state["status"] == "playing":
        groups = {}
        for m in board.legal_moves:
            groups.setdefault(board.piece_at(m.from_square).piece_type, []).append((board.san(m), m.uci()))
        lines.append("**Your move (white).** Click a move:")
        lines.append("")
        for ptype in (chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN, chess.KING):
            if ptype in groups:
                links = " ".join(ctx.link(f"chess|move|{u}", f"`{s}`") for s, u in sorted(groups[ptype]))
                lines.append(f"{GLYPH[ptype]} {links}<br/>")
    else:
        result = {"white": "**Visitors checkmated the bot!** 🏆", "black": "**The bot wins.** 👾", "draw": "**Draw.** 🤝"}
        lines.append(result[state["status"]])
    s = state["stats"]
    lines += ["", f"{ctx.link('chess|new', '🔄 New game')}", "",
              f"<sub>Visitors {s['white']} · Bot {s['black']} · Draws {s['draw']} &nbsp;|&nbsp; move {state['ply'] // 2 + 1} &nbsp;|&nbsp; last: {last_moves(state['moves'])}</sub>"]
    return "\n".join(lines)
