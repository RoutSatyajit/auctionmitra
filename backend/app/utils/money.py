"""Indian currency formatting."""


def format_inr(amount: int | None) -> str | None:
    """Format rupees in Indian digit grouping: 6200000 -> '₹62,00,000'."""
    if amount is None:
        return None
    sign = "-" if amount < 0 else ""
    digits = str(abs(int(amount)))
    if len(digits) <= 3:
        grouped = digits
    else:
        head, tail = digits[:-3], digits[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        grouped = ",".join(parts) + "," + tail
    return f"{sign}₹{grouped}"


def format_inr_short(amount: int | None) -> str | None:
    """Short form for cards: 6200000 -> '₹62 lakh', 24000000 -> '₹2.4 crore'."""
    if amount is None:
        return None
    if amount >= 1_00_00_000:
        value, unit = amount / 1_00_00_000, "crore"
    elif amount >= 1_00_000:
        value, unit = amount / 1_00_000, "lakh"
    else:
        return format_inr(amount)
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return f"₹{text} {unit}"
