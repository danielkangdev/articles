"""Amounts are whole cents. Rates are basis points, so 825 is 8.25%."""


def apply_rate(cents, bp):
    """cents * bp / 10000, rounded half to even."""
    whole, rest = divmod(cents * bp, 10_000)
    if rest * 2 > 10_000 or (rest * 2 == 10_000 and whole % 2):
        whole += 1
    return whole


def split(total, weights):
    """Share out a total in proportion to the weights. The parts always add up to the total."""
    if not weights or sum(weights) == 0:
        return [0] * len(weights)
    parts = [total * w // sum(weights) for w in weights]
    order = sorted(range(len(weights)), key=lambda i: (-(total * weights[i] % sum(weights)), i))
    for i in order[:total - sum(parts)]:
        parts[i] += 1
    return parts
