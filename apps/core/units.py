"""
Unit conversion utilities.
Base units:
- Weight: grams ('g')
- Volume: millilitres ('ml')
- Count: pieces ('pc')
- Packaging: cartons (indivisible: 20 packets per carton)
"""

from decimal import Decimal

from apps.core.errors import UnitMismatch
from apps.core.money import qty

# Conversion factors to base units
UNIT_KINDS = {
    # Weight (base unit: g)
    "kg": ("weight", Decimal(1000)),
    "g": ("weight", Decimal(1)),
    # Volume (base unit: ml)
    "l": ("volume", Decimal(1000)),
    "litre": ("volume", Decimal(1000)),
    "ml": ("volume", Decimal(1)),
    # Count (base unit: pc)
    "pc": ("count", Decimal(1)),
    "piece": ("count", Decimal(1)),
    "packet": ("count", Decimal(1)),
    "pouch": ("count", Decimal(1)),
    "carton": ("count", Decimal(20)),  # Standard benchmark carton = 20 packets
}


def convert(amount, from_unit: str, to_unit: str) -> Decimal:
    """
    Converts amount from from_unit to to_unit.
    Raises UnitMismatch if units belong to different physical dimensions (e.g. kg to ml).
    """
    from_u = from_unit.strip().lower()
    to_u = to_unit.strip().lower()

    if from_u not in UNIT_KINDS:
        raise ValueError(f"Unknown source unit: {from_unit!r}")
    if to_u not in UNIT_KINDS:
        raise ValueError(f"Unknown target unit: {to_unit!r}")

    from_kind, from_factor = UNIT_KINDS[from_u]
    to_kind, to_factor = UNIT_KINDS[to_u]

    if from_kind != to_kind:
        raise UnitMismatch(
            f"Cannot convert between different physical dimensions: "
            f"{from_unit!r} ({from_kind}) and {to_unit!r} ({to_kind})."
        )

    # Convert to base unit then to target unit using Decimal
    d_amount = qty(amount)
    base_qty = d_amount * from_factor
    target_qty = base_qty / to_factor

    return qty(target_qty)


def packets_to_cartons(packets, packets_per_carton: int = 20) -> tuple[int, int, int]:
    """
    Converts packet count into carton breakdown.
    Cartons are indivisible physical packing units.
    Returns:
        (full_cartons, remainder_packets, total_cartons_needed)
    Example:
        packets_to_cartons(188) -> (9, 8, 10)
    """
    if packets < 0:
        raise ValueError("Packet count cannot be negative.")

    p = int(packets)
    full_cartons = p // packets_per_carton
    remainder = p % packets_per_carton
    total_cartons = full_cartons + (1 if remainder > 0 else 0)

    return full_cartons, remainder, total_cartons
