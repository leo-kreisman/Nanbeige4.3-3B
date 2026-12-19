from decimal import Decimal, ROUND_HALF_UP

from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

def cents(text):
    """Convert a decimal string to integer cents using Decimal and ROUND_HALF_UP.

    Raises:
        ValueError: If the input amount is negative, NaN, Infinity, or invalid numeric input.
    """
    try:
        amount = Decimal(text)
    except InvalidOperation:
        raise ValueError('Cannot convert NaN, Infinity, or invalid numeric input to cents')
    if not amount.is_finite():
        raise ValueError('Cannot convert NaN, Infinity, or invalid numeric input to cents')
    if amount < 0:
        raise ValueError('Cannot convert negative amounts to cents')
    return int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))

def subtotal(lines):
    """Sum quantity * unit_cents for dictionaries in lines.

    Empty list is zero.

    Raises:
        ValueError: If any line is not a dictionary, or any required field
            (quantity / unit_cents) is missing, or if quantity / unit_cents
            is a boolean, non-integer, or negative.
    """
    total = Decimal('0')
    for line in lines:
        if not isinstance(line, dict):
            raise ValueError('Each line must be a dictionary')
        if 'quantity' not in line or 'unit_cents' not in line:
            raise ValueError('Each line must contain required fields quantity and unit_cents')
        quantity = line['quantity']
        unit_cents = line['unit_cents']
        if isinstance(quantity, bool) or isinstance(unit_cents, bool):
            raise ValueError('Quantity and unit_cents must be integers, not booleans')
        if not isinstance(quantity, int) or not isinstance(unit_cents, int):
            raise ValueError('Quantity and unit_cents must be integers')
        if quantity < 0 or unit_cents < 0:
            raise ValueError('Quantity and unit_cents must not be negative')
        total += Decimal(quantity) * Decimal(unit_cents)
    return int(total)

def discount(total, basis_points):
    """Return the integer half-up discounted total in cents.

    ``total`` must be a nonnegative integer (not a bool) and
    ``basis_points`` must be an integer from 0 through 10000 (not a bool).
    A basis of 1000 corresponds to a 10 percent discount.

    Raises:
        ValueError: If either argument fails validation.
    """
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError('total must be a nonnegative integer, not a boolean')
    if isinstance(basis_points, bool) or not isinstance(basis_points, int) or (not 0 <= basis_points <= 10000):
        raise ValueError('basis_points must be an integer from 0 through 10000, not a boolean')
    discounted_cents = (Decimal(total) * Decimal(10000 - basis_points) / Decimal(10000)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return int(discounted_cents)

def tax(total, basis_points):
    """Return the integer half-up tax amount in cents.

    ``total`` must be a nonnegative integer (not a bool).
    ``basis_points`` must be an integer (not a bool) that may exceed 10000.

    Raises:
        ValueError: If either argument fails validation.
    """
    if isinstance(total, bool) or not isinstance(total, int) or total < 0:
        raise ValueError('total must be a nonnegative integer, not a boolean')
    if isinstance(basis_points, bool) or not isinstance(basis_points, int):
        raise ValueError('basis_points must be an integer, not a boolean')
    tax_cents = (Decimal(total) * Decimal(basis_points) / Decimal(10000)).quantize(Decimal('1'), rounding=ROUND_HALF_UP)
    return int(tax_cents)

def invoice(lines, discount_bps=0, tax_bps=0, currency='EUR'):
    """Build an invoice from lines, applying discount then tax.

    Only EUR is accepted; any other currency raises ValueError.

    Returns a dict with keys: currency, subtotal, discounted, tax, total.
    All monetary values are integer cents.
    """
    if currency != 'EUR':
        raise ValueError('Only EUR is accepted')
    subtotal_cents = int(subtotal(lines))
    discounted_cents = discount(subtotal_cents, discount_bps)
    tax_cents = tax(discounted_cents, tax_bps)
    total_cents = discounted_cents + tax_cents
    return {'currency': currency, 'subtotal': int(subtotal_cents), 'discounted': int(discounted_cents), 'tax': int(tax_cents), 'total': int(total_cents)}

def format_money(value):
    """Convert a nonnegative integer number of cents to a string with exactly two decimal places.

    Excludes booleans (treated as invalid).

    Raises:
        ValueError: If ``value`` is not a nonnegative integer (not a bool).
    """
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError('value must be a nonnegative integer, not a boolean')
    return f'{value // 100:,}.{value % 100:02d}'

def merge_lines(lines):
    """Combine identical sku and unit_cents pairs in first-seen order.

    Each line is a dict with keys ``sku``, ``quantity``, and ``unit_cents``.
    Identical ``sku`` + ``unit_cents`` pairs are merged by summing their
    ``quantity`` while preserving the first-seen order of the pairs.
    The input list and dicts are not mutated.

    Returns a new list of dicts with the same keys, where each merged line
    has ``quantity`` as an integer and ``unit_cents`` as an integer.
    """
    merged = []
    seen = {}
    for line in lines:
        sku = line['sku']
        unit_cents = line['unit_cents']
        key = (sku, unit_cents)
        if key in seen:
            seen[key]['quantity'] += line['quantity']
        else:
            entry = dict(line)
            entry['quantity'] = line['quantity']
            seen[key] = entry
            merged.append(entry)
    return merged
