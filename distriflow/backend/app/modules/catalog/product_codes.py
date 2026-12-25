"""Stable internal product identifiers, unrelated to supplier or rack position."""

from uuid import uuid4


def new_product_code() -> str:
    # Compact 48-bit random suffix; database UNIQUE is the final concurrency guard.
    # Never derive identity from an editable name, supplier, grade or row count.
    return f"SP-{uuid4().hex[:12].upper()}"
