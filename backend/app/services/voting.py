"""Quadratic Voting math.

Honors the *Pluralism* principle: it costs n^2 credits to cast n votes on a single
proposal, making it expensive for any single voter to dominate many issues.
"""


def quadratic_cost(weight: int) -> int:
    return weight * weight


def tally(votes: list[tuple[int, int]]) -> dict:
    """Return aggregate stats for a list of (weight, credits_spent) tuples."""
    total_weight = sum(w for w, _ in votes)
    total_credits = sum(c for _, c in votes)
    support = sum(w for w, _ in votes if w > 0)
    oppose = sum(-w for w, _ in votes if w < 0)
    return {
        "voters": len(votes),
        "net_weight": total_weight,
        "support_weight": support,
        "oppose_weight": oppose,
        "total_credits_spent": total_credits,
    }
