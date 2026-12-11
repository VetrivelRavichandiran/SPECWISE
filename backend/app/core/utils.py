"""Small shared helpers."""
import enum


def to_enum(enum_cls, value, default=None):
    """Convert a string to an enum member, accepting value or name."""
    if isinstance(value, enum_cls):
        return value
    if value is None:
        return default
    try:
        return enum_cls(value)
    except (ValueError, KeyError):
        pass
    try:
        return enum_cls[str(value).upper().replace("-", "_")]
    except (ValueError, KeyError):
        return default
