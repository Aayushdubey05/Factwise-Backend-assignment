from django.db import IntegrityError, transaction
from django.utils import timezone
 
from project_board_base import ProjectBoardBase
 
from ..constants import (
    BoardStatus,
    TaskStatus,
    MAX_BOARD_DESC_LEN,
    MAX_BOARD_NAME_LEN,
    MAX_TASK_DESC_LEN,
    MAX_TASK_TITLE_LEN,
)
from ..exceptions import DuplicateError, InvalidStateError, ValidationError
from ..exporter import write_export
from ..models import Board, Task, Team, TeamMember, User
from ..utils import EMPTY_RESPONSE, get_or_raise, resolve_time
from ..validators import (
    parse_json,
    require_field,
    to_json,
    validate_choice,
    validate_datetime,
    validate_id,
    validate_string,
)
 
 
class BoardService(ProjectBoardBase):
    def create_board(self, request: str):
        data = parse_json(request)
        name = validate_string(
            require_field(data, "name"), "name", MAX_BOARD_NAME_LEN
        )
        description = (
            validate_string(
                data.get("description"), "description", MAX_BOARD_DESC_LEN,
                required=False,
            )
            or ""
        )
        team = get_or_raise(
            Team, validate_id(require_field(data, "team_id"), "team_id"), "Team"
        )
        created = resolve_time(
            validate_datetime(data.get("creation_time"), "creation_time")
        )
        try:
            with transaction.atomic():
                board = Board.objects.create(
                    team=team, name=name, description=description,
                    creation_time=created,
                )
        except IntegrityError:
            raise DuplicateError(
                f"Board '{name}' already exists in this team"
            ) from None
        return to_json({"id": str(board.id)})
 
    def close_board(self, request: str) -> str:
        data = parse_json(request)
        board_id = validate_id(require_field(data, "id"))
        with transaction.atomic():
            board = get_or_raise(Board, board_id, "Board")
            if board.status == BoardStatus.CLOSED:
                raise InvalidStateError("Board is already closed")
            pending = board.tasks.exclude(status=TaskStatus.COMPLETE).count()
            if pending:
                raise InvalidStateError(
                    f"Board has {pending} task(s) not marked COMPLETE"
                )
            board.status = BoardStatus.CLOSED
            board.end_time = timezone.now()
            board.save(update_fields=["status", "end_time"])
        return EMPTY_RESPONSE
 
    def add_task(self, request: str) -> str:
        data = parse_json(request)
        title = validate_string(
            require_field(data, "title"), "title", MAX_TASK_TITLE_LEN
        )
        description = (
            validate_string(
                data.get("description"), "description", MAX_TASK_DESC_LEN,
                required=False,
            )
            or ""
        )
        board = get_or_raise(
            Board, validate_id(require_field(data, "board_id"), "board_id"),
            "Board",
        )
        user = get_or_raise(
            User, validate_id(require_field(data, "user_id"), "user_id"), "User"
        )
        created = resolve_time(
            validate_datetime(data.get("creation_time"), "creation_time")
        )
 
        if board.status != BoardStatus.OPEN:
            raise InvalidStateError("Tasks can only be added to an OPEN board")
        if not TeamMember.objects.filter(team_id=board.team_id, user=user).exists():
            raise ValidationError(
                f"User '{user.id}' is not a member of the board's team"
            )
        try:
            with transaction.atomic():
                task = Task.objects.create(
                    board=board, title=title, description=description,
                    user=user, creation_time=created,
                )
        except IntegrityError:
            raise DuplicateError(
                f"Task '{title}' already exists on this board"
            ) from None
        return to_json({"id": str(task.id)})
 
    def update_task_status(self, request: str):
        data = parse_json(request)
        task_id = validate_id(require_field(data, "id"))
        status = validate_choice(
            require_field(data, "status"), "status", TaskStatus.ALL
        )
        task = get_or_raise(Task, task_id, "Task", select_related=("board",))
        if task.board.status == BoardStatus.CLOSED:
            raise InvalidStateError("Cannot update a task on a CLOSED board")
        if task.status != status:
            task.status = status
            task.save(update_fields=["status"])
        return EMPTY_RESPONSE
 
    def list_boards(self, request: str) -> str:
        data = parse_json(request)
        team = get_or_raise(
            Team, validate_id(require_field(data, "id")), "Team"
        )
        rows = (
            Board.objects.filter(team=team, status=BoardStatus.OPEN)
            .order_by("creation_time")
            .values("id", "name")
        )
        return to_json([{"id": str(r["id"]), "name": r["name"]} for r in rows])
 
    def export_board(self, request: str) -> str:
        data = parse_json(request)
        board = get_or_raise(
            Board, validate_id(require_field(data, "id")), "Board",
            select_related=("team",),
        )
        tasks = list(board.tasks.select_related("user").order_by("creation_time"))
        return to_json({"out_file": write_export(board, tasks)})