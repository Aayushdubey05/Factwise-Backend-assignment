import json
from datetime import datetime
from typing import Any, Iterable, Optional

from .constants import DATETIME_FORMAT
from .exceptions import ValidationError

def parse_json(request: str, expected: type=dict) -> Any:
    if not isinstance(request, str) or not request.strip():
        raise ValidationError("Request must be a non-empty JSON string")

    try:
        data = json.loads(request)
    except json.JSONDecodeError as e:
        raise ValidationError(f"Malformed Json {e.msg}") from e

    if not isinstance(data, expected):
        raise ValidationError(
            f"Request must be a JSON {_json_type_name(expected)}"
        )

    return data

def to_json(payload: Any) -> str:
    return json.dumps(payload)

def _json_type_name(tp: type) -> str:
    return {dict: "object", list: "array"}.get(tp, tp.__name__)

def require_field(data: dict, key: str) -> Any:
    if key not in data or data[key] is None:
        raise ValidationError(f"'{key}' is required")
    return data[key]

def require_object(data: dict, key: str) -> dict:
    """Return a nested JSON object (e.g. the 'user' block of update_user)."""
    value = require_field(data, key)
    if not isinstance(value, dict):
        raise ValidationError(f"'{key}' must be a JSON object")
    return value


def validate_string(
    value: Any,
    field: str,
    max_len: int,
    required: bool = True,
) -> Optional[str]:
    """Validate a string field and return it stripped.
 
    required=True  -> must be a non-blank string.
    required=False -> None or "" is accepted and returned as "" / None.
    """
    if value is None:
        if required:
            raise ValidationError(f"'{field}' is required")
        return None
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a string")
    cleaned = value.strip()
    if required and not cleaned:
        raise ValidationError(f"'{field}' must not be empty")
    if len(cleaned) > max_len:
        raise ValidationError(
            f"'{field}' can be at most {max_len} characters "
            f"(got {len(cleaned)})"
        )
    return cleaned

def validate_id(value: Any, field: str = "id") -> str:
    """IDs are opaque strings; existence is checked by the implementation."""
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValidationError(f"'{field}' must be a string")
    cleaned = str(value).strip()
    if not cleaned:
        raise ValidationError(f"'{field}' must not be empty")
    return cleaned

def validate_choice(value: Any, field: str, choices: Iterable[str]) -> str:
    """Value must be one of `choices` (exact match, e.g. task status)."""
    choices = tuple(choices)
    if not isinstance(value, str) or value not in choices:
        raise ValidationError(
            f"'{field}' must be one of: {', '.join(choices)}"
        )
    return value

def validate_id_list(value: Any, field: str, max_items: int) -> list:
    """A non-empty list of unique IDs with at most `max_items` entries."""
    if not isinstance(value, list):
        raise ValidationError(f"'{field}' must be a list")
    if not value:
        raise ValidationError(f"'{field}' must not be empty")
    if len(value) > max_items:
        raise ValidationError(
            f"'{field}' can contain at most {max_items} entries "
            f"(got {len(value)})"
        )
    ids = [validate_id(v, f"{field}[{i}]") for i, v in enumerate(value)]
    if len(set(ids)) != len(ids):
        raise ValidationError(f"'{field}' contains duplicate ids")
    return ids

def validate_datetime(value: Any, field: str) -> Optional[datetime]:
    """Optional timestamp from the client. Accepts ISO-8601 strings.
 
    Returns None when the field is absent so the caller can default to now().
    """
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValidationError(f"'{field}' must be a date-time string")
    try:
        return datetime.fromisoformat(value.strip())
    except ValueError:
        pass
    try:
        return datetime.strptime(value.strip(), DATETIME_FORMAT)
    except ValueError as exc:
        raise ValidationError(
            f"'{field}' must be ISO-8601 or '{DATETIME_FORMAT}'"
        ) from exc



def format_datetime(value: Optional[datetime]) -> Optional[str]:
    """Format a datetime for API output."""
    return value.strftime(DATETIME_FORMAT) if value else None