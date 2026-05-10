"""Helpers for PostgreSQL ENUM columns backed by Python enums."""


def enum_values(enum_cls: type) -> list[str]:
    """Return persisted labels (``member.value``) for SQLAlchemy ``Enum(..., values_callable=...)``."""
    return [member.value for member in enum_cls]
