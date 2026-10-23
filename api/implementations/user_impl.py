from django.db import IntegrityError, transaction
from user_base import UserBase


from ..constants import (
    MAX_USER_NAME_LEN,
    MAX_USER_DISPLAY_NAME_LEN_CREATE,
    MAX_USER_DISPLAY_NAME_LEN_UPDATE,
)
from ..exceptions import DuplicateError, ValidationError
from ..models import Team, User
from ..utils import EMPTY_RESPONSE, get_or_raise
from ..validators import (
    format_datetime,
    parse_json,
    require_field,
    require_object,
    to_json,
    validate_id,
    validate_string,
)


class UserService(UserBase):
    """Concrete implementation of the user APIs."""
 
    def create_user(self, request: str) -> str:
        data = parse_json(request)
        name = validate_string(
            require_field(data, "name"), "name", MAX_USER_NAME_LEN
        )
        display_name = validate_string(
            require_field(data, "display_name"),
            "display_name",
            MAX_USER_DISPLAY_NAME_LEN_CREATE,
        )
        try:
            with transaction.atomic():
                user = User.objects.create(name=name, display_name=display_name)
        except IntegrityError:
            raise DuplicateError(f"User name '{name}' already exists") from None
        return to_json({"id": str(user.id)})
 
    def list_users(self) -> str:
        rows = User.objects.order_by("creation_time").values(
            "id", "name", "display_name", "creation_time"
        )
        return to_json(
            [
                {
                    "id": str(r["id"]),
                    "name": r["name"],
                    "display_name": r["display_name"],
                    "creation_time": format_datetime(r["creation_time"]),
                }
                for r in rows
            ]
        )
 
    def describe_user(self, request: str) -> str:
        data = parse_json(request)
        user = get_or_raise(
            User, validate_id(require_field(data, "id")), "User"
        )
        return to_json(
            {
                "name": user.name,
                "display_name": user.display_name,
                # the spec's response key is "description"; users only have a
                # display name, so it is exposed under both keys
                "description": user.display_name,
                "creation_time": format_datetime(user.creation_time),
            }
        )
 
    def update_user(self, request: str) -> str:
        data = parse_json(request)
        user = get_or_raise(
            User, validate_id(require_field(data, "id")), "User"
        )
        changes = require_object(data, "user")
 
        if "name" in changes:
            name = validate_string(changes["name"], "user.name", MAX_USER_NAME_LEN)
            if name != user.name:
                raise ValidationError("User name cannot be updated")
 
        if "display_name" in changes:
            user.display_name = validate_string(
                changes["display_name"],
                "user.display_name",
                MAX_USER_DISPLAY_NAME_LEN_UPDATE,
            )
            user.save(update_fields=["display_name"])
        return EMPTY_RESPONSE
 
    def get_user_teams(self, request: str) -> str:
        data = parse_json(request)
        user = get_or_raise(
            User, validate_id(require_field(data, "id")), "User"
        )
        rows = (
            Team.objects.filter(members=user)
            .order_by("creation_time")
            .values("id", "name", "description", "creation_time")
        )
        return to_json(
            [
                {
                    "id": str(r["id"]),
                    "name": r["name"],
                    "description": r["description"],
                    "creation_time": format_datetime(r["creation_time"]),
                }
                for r in rows
            ]
        )