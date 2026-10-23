from django.db import IntegrityError, transaction
 
from team_base import TeamBase
 
from ..constants import MAX_TEAM_DESC_LEN, MAX_TEAM_NAME_LEN, MAX_USERS_PER_TEAM
from ..exceptions import DuplicateError, InvalidStateError
from ..models import Team, TeamMember, User
from ..utils import EMPTY_RESPONSE, fetch_users_or_raise, get_or_raise
from ..validators import (
    format_datetime,
    parse_json,
    require_field,
    require_object,
    to_json,
    validate_id,
    validate_id_list,
    validate_string,
)
 
 
def _team_dict(team: Team) -> dict:
    return {
        "id": str(team.id),
        "name": team.name,
        "description": team.description,
        "creation_time": format_datetime(team.creation_time),
        "admin": str(team.admin_id),
    }
 
 
class TeamService(TeamBase):
    """Concrete implementation of the team APIs.
 
    Assumptions (also listed in the README):
      * the admin is automatically a member of the team and cannot be removed
        until another admin is set via update_team;
      * add/remove are idempotent for membership (adding an existing member or
        removing a non-member is a no-op) but strict for user existence.
    """
 
    def create_team(self, request: str) -> str:
        data = parse_json(request)
        name = validate_string(
            require_field(data, "name"), "name", MAX_TEAM_NAME_LEN
        )
        description = (
            validate_string(
                data.get("description"), "description", MAX_TEAM_DESC_LEN,
                required=False,
            )
            or ""
        )
        admin = get_or_raise(
            User, validate_id(require_field(data, "admin"), "admin"), "User"
        )
        try:
            with transaction.atomic():
                team = Team.objects.create(
                    name=name, description=description, admin=admin
                )
                TeamMember.objects.create(team=team, user=admin)
        except IntegrityError:
            raise DuplicateError(f"Team name '{name}' already exists") from None
        return to_json({"id": str(team.id)})
 
    def list_teams(self) -> str:
        return to_json(
            [_team_dict(t) for t in Team.objects.order_by("creation_time")]
        )
 
    def describe_team(self, request: str) -> str:
        data = parse_json(request)
        team = get_or_raise(
            Team, validate_id(require_field(data, "id")), "Team"
        )
        return to_json(_team_dict(team))
 
    def update_team(self, request: str) -> str:
        data = parse_json(request)
        team = get_or_raise(
            Team, validate_id(require_field(data, "id")), "Team"
        )
        changes = require_object(data, "team")
 
        fields = []
        if "name" in changes:
            team.name = validate_string(
                changes["name"], "team.name", MAX_TEAM_NAME_LEN
            )
            fields.append("name")
        if "description" in changes:
            team.description = (
                validate_string(
                    changes["description"], "team.description",
                    MAX_TEAM_DESC_LEN, required=False,
                )
                or ""
            )
            fields.append("description")
        new_admin = None
        if "admin" in changes:
            new_admin = get_or_raise(
                User, validate_id(changes["admin"], "team.admin"), "User"
            )
            team.admin = new_admin
            fields.append("admin")
 
        try:
            with transaction.atomic():
                if new_admin is not None:
                    self._ensure_member(team, new_admin)
                if fields:
                    team.save(update_fields=fields)
        except IntegrityError:
            raise DuplicateError(f"Team name '{team.name}' already exists") from None
        return EMPTY_RESPONSE
 
    def add_users_to_team(self, request: str):
        data = parse_json(request)
        team = get_or_raise(
            Team, validate_id(require_field(data, "id")), "Team"
        )
        ids = validate_id_list(
            require_field(data, "users"), "users", MAX_USERS_PER_TEAM
        )
        # de-duplicate by real UUID (same user written in two formats)
        users = list({u.id: u for u in fetch_users_or_raise(ids)}.values())
 
        with transaction.atomic():
            existing = set(
                TeamMember.objects.filter(team=team).values_list("user_id", flat=True)
            )
            new_users = [u for u in users if u.id not in existing]
            if len(existing) + len(new_users) > MAX_USERS_PER_TEAM:
                raise InvalidStateError(
                    f"A team can have at most {MAX_USERS_PER_TEAM} users"
                )
            TeamMember.objects.bulk_create(
                [TeamMember(team=team, user=u) for u in new_users],
                ignore_conflicts=True,
            )
        return EMPTY_RESPONSE
 
    def remove_users_from_team(self, request: str):
        data = parse_json(request)
        team = get_or_raise(
            Team, validate_id(require_field(data, "id")), "Team"
        )
        ids = validate_id_list(
            require_field(data, "users"), "users", MAX_USERS_PER_TEAM
        )
        users = fetch_users_or_raise(ids)
        user_ids = {u.id for u in users}
        if team.admin_id in user_ids:
            raise InvalidStateError(
                "The team admin cannot be removed; assign a new admin first"
            )
        TeamMember.objects.filter(team=team, user_id__in=user_ids).delete()
        return EMPTY_RESPONSE
 
    def list_team_users(self, request: str):
        data = parse_json(request)
        team = get_or_raise(
            Team, validate_id(require_field(data, "id")), "Team"
        )
        rows = (
            User.objects.filter(teammember__team=team)
            .order_by("name")
            .values("id", "name", "display_name")
        )
        return to_json(
            [
                {
                    "id": str(r["id"]),
                    "name": r["name"],
                    "display_name": r["display_name"],
                }
                for r in rows
            ]
        )
 
    @staticmethod
    def _ensure_member(team: Team, user: User) -> None:
        """Add `user` to `team` if needed, respecting the size cap."""
        if TeamMember.objects.filter(team=team, user=user).exists():
            return
        if TeamMember.objects.filter(team=team).count() >= MAX_USERS_PER_TEAM:
            raise InvalidStateError(
                f"A team can have at most {MAX_USERS_PER_TEAM} users"
            )
        TeamMember.objects.create(team=team, user=user)
 
