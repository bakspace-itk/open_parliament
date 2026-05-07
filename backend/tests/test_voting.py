from app.services.voting import quadratic_cost, tally


def test_quadratic_cost_grows_quadratically():
    assert quadratic_cost(0) == 0
    assert quadratic_cost(1) == 1
    assert quadratic_cost(3) == 9
    assert quadratic_cost(-3) == 9
    assert quadratic_cost(5) == 25


def test_tally_separates_support_and_oppose():
    votes = [(3, 9), (-2, 4), (1, 1), (5, 25)]
    result = tally(votes)
    assert result["voters"] == 4
    assert result["support_weight"] == 9
    assert result["oppose_weight"] == 2
    assert result["net_weight"] == 7
    assert result["total_credits_spent"] == 39


def test_dominating_one_issue_is_expensive():
    """A voter spending 81 credits gets only 9 weight — pluralism guard."""
    assert quadratic_cost(9) == 81
