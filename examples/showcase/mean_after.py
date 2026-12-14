"""Targeted empty-list repair for the Slopward comparison."""


def mean(values):
    if not values:
        return None
    return sum(values) / len(values)
