"""Warehouse-approved grade policy, expressed in cartons (Thùng)."""


def storage_policy(grade):
    if grade not in {1, 2, 3, 4, 5}:
        return None
    return {"levels": [6 - grade], "capacity": 1}


def legacy_storage_policy(grade):
    """Only for historical non-carton receipts, never for the unit-slot layout."""
    if grade not in {1, 2, 3, 4, 5}:
        return None
    first_level = (5 - grade) * 2 + 1
    return {"levels": [first_level, first_level + 1], "capacity": 1000 - grade * 100}
