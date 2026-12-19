from decimal import Decimal, ROUND_HALF_UP


def cents(text):
    """Convert a decimal string to integer cents using Decimal and ROUND_HALF_UP.

    Rejects negative amounts with ValueError.
    Rejects NaN, Infinity and invalid numeric input with ValueError.
    """
    try:
        amount = Decimal(text)
    except Exception:
        raise ValueError("Cannot convert invalid numeric input to cents")

    # Reject NaN, Infinity and other non-finite numeric values
    if not amount.is_finite():
        raise ValueError("Cannot convert non-finite numeric input to cents")

    if amount < 0:
        raise ValueError("Cannot convert negative amount to cents")

    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def subtotal(lines):
    """Sum quantity * unit_cents for dictionaries. Empty list is zero.

    Rejects booleans, non-integers and negative quantities/unit_cents with ValueError.
    """
    total = 0
    for line in lines:
        quantity = line["quantity"]
        unit_cents = line["unit_cents"]

        # Reject booleans (bool is a subclass of int in Python)
        if isinstance(quantity, bool) or isinstance(unit_cents, bool):
            raise ValueError("Quantity and unit_cents must be integers, not booleans")

        # Reject non-integers
        if not isinstance(quantity, int) or not isinstance(unit_cents, int):
            raise ValueError("Quantity and unit_cents must be integers")

        # Reject negative quantities/unit_cents
        if quantity < 0 or unit_cents < 0:
            raise ValueError("Quantity and unit_cents must not be negative")

        total += quantity * unit_cents
    return total


def discount(total, basis_points):
    """Return the integer half-up discounted total.

    1000 basis_points means 10 percent.
    Requires nonnegative integer total and integer basis_points from 0 through 10000,
    excluding bool.
    """
    # Reject booleans (bool is a subclass of int in Python)
    if isinstance(total, bool) or isinstance(basis_points, bool):
        raise ValueError("total and basis_points must be integers, not booleans")

    # Require nonnegative integer total
    if not isinstance(total, int) or total < 0:
        raise ValueError("total must be a nonnegative integer")

    # Require integer basis_points from 0 through 10000
    if not isinstance(basis_points, int) or not (0 <= basis_points <= 10000):
        raise ValueError("basis_points must be an integer from 0 through 10000")

    # Compute discount percentage and apply ROUND_HALF_UP
    percentage = Decimal(basis_points) / Decimal(1000)
    discounted = (Decimal(total) * (Decimal(1) - percentage)).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
    return int(discounted)
