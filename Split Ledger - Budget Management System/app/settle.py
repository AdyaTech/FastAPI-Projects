"""Money logic. All amounts are integer paise so there are no floating-point errors."""


def split_equal(total: int, member_ids: list[int]) -> dict[int, int]:
    """Split `total` paise as evenly as possible; the leftover paise go to the first members."""
    base, rem = divmod(total, len(member_ids))
    return {m: base + (1 if i < rem else 0) for i, m in enumerate(member_ids)}


def settle_up(balances: dict[int, int]) -> list[dict]:
    """Turn net balances (positive = is owed, negative = owes) into a short list of payments.

    Each payment fully settles at least one person, so there are at most n-1 payments.
    """
    creditors = sorted(([m, b] for m, b in balances.items() if b > 0), key=lambda x: -x[1])
    debtors = sorted(([m, -b] for m, b in balances.items() if b < 0), key=lambda x: -x[1])
    payments, i, j = [], 0, 0
    while i < len(debtors) and j < len(creditors):
        pay = min(debtors[i][1], creditors[j][1])
        payments.append({"from": debtors[i][0], "to": creditors[j][0], "amount": pay})
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1
    return payments
