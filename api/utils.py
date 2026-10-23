import uuid
from datetime import datetime
from typing import Iterable, List, Optional

from django.utils import timezone

from .exceptions import NotFoundError
from .models import User
from .validators import to_json

EMPTY_RESPONSE = to_json({})

def parse_uuid(value) -> Optional[uuid.UUID]:
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        return None

def get_or_raise(model, obj_id, label: str, select_related: Iterable[str] = ()):
    parsed = parse_uuid(obj_id)
    if parsed is None:
        raise NotFoundError(f"{label} '{obj_id}' not found")

    queryset = model.objects.select_related(*select_related)

    try:
        return queryset.get(pk=parsed)
    except model.DoesNotExist:
        raise NotFoundError(f"{label} '{obj_id} not found'") from None

def fetch_users_or_raise(ids: List[str]) -> List[User]:
    parsed = {i: parse_uuid(i) for i in ids}
    valid = [p for p in parsed.values() if p is not None]
    found = {u.id: u for u in User.objects.filter(id__in=valid)}
    missing = [i for i, p in parsed.items() if p is None or p not in found]
    if missing:
        raise NotFoundError(f"User(s) not found: {', '.join(missing)}")
    return [found[parsed[i]] for i in ids]

def resolve_time(value: Optional[datetime]) -> datetime:
    if value is None:
        return timezone.now()
    if timezone.is_naive(value):
        return timezone.make_aware(value)

    return value


