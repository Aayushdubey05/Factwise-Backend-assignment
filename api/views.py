import json
from django.http import JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from .implementations.user_impl import UserService
from .implementations.team_impl import TeamService
from .implementations.board_impl import BoardService
from .exceptions import (
    ValidationError,
    NotFoundError,
    DuplicateError,
    InvalidStateError,
)


def handle_exception(view_func):
    def wrapper(self, request, *args, **kwargs):
        try:
            return view_func(self, request, *args, **kwargs)
        except ValidationError as e:
            return JsonResponse({"error": str(e), "code": "VALIDATION_ERROR"}, status=400)
        except NotFoundError as e:
            return JsonResponse({"error": str(e), "code": "NOT_FOUND"}, status=404)
        except DuplicateError as e:
            return JsonResponse({"error": str(e), "code": "DUPLICATE"}, status=409)
        except InvalidStateError as e:
            return JsonResponse({"error": str(e), "code": "INVALID_STATE"}, status=409)
        except Exception as e:
            return JsonResponse({"error": str(e), "code": "INTERNAL_ERROR"}, status=500)
    return wrapper


def parse_body(request):
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        raise ValidationError("Malformed JSON")


@method_decorator(csrf_exempt, name="dispatch")
class UserListView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = UserService()

    @handle_exception
    def get(self, request):
        return JsonResponse(json.loads(self.service.list_users()), safe=False)

    @handle_exception
    def post(self, request):
        body = request.body.decode("utf-8")
        result = self.service.create_user(body)
        return JsonResponse(json.loads(result), status=201)


@method_decorator(csrf_exempt, name="dispatch")
class UserDetailView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = UserService()

    @handle_exception
    def get(self, request, user_id):
        body = json.dumps({"id": user_id})
        result = self.service.describe_user(body)
        return JsonResponse(json.loads(result))

    @handle_exception
    def patch(self, request, user_id):
        body_data = parse_body(request)
        body_data["id"] = user_id
        body = json.dumps(body_data)
        result = self.service.update_user(body)
        return JsonResponse(json.loads(result), status=200)

    @handle_exception
    def delete(self, request, user_id):
        return JsonResponse({"error": "Not implemented"}, status=501)


@method_decorator(csrf_exempt, name="dispatch")
class UserTeamsView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = UserService()

    @handle_exception
    def get(self, request, user_id):
        body = json.dumps({"id": user_id})
        result = self.service.get_user_teams(body)
        return JsonResponse(json.loads(result), safe=False)


@method_decorator(csrf_exempt, name="dispatch")
class TeamListView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = TeamService()

    @handle_exception
    def get(self, request):
        result = self.service.list_teams()
        return JsonResponse(json.loads(result), safe=False)

    @handle_exception
    def post(self, request):
        body = request.body.decode("utf-8")
        result = self.service.create_team(body)
        return JsonResponse(json.loads(result), status=201)


@method_decorator(csrf_exempt, name="dispatch")
class TeamDetailView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = TeamService()

    @handle_exception
    def get(self, request, team_id):
        body = json.dumps({"id": team_id})
        result = self.service.describe_team(body)
        return JsonResponse(json.loads(result))

    @handle_exception
    def patch(self, request, team_id):
        body_data = parse_body(request)
        body_data["id"] = team_id
        body = json.dumps(body_data)
        result = self.service.update_team(body)
        return JsonResponse(json.loads(result), status=200)


@method_decorator(csrf_exempt, name="dispatch")
class TeamMembersView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = TeamService()

    @handle_exception
    def get(self, request, team_id):
        body = json.dumps({"id": team_id})
        result = self.service.list_team_users(body)
        return JsonResponse(json.loads(result), safe=False)

    @handle_exception
    def post(self, request, team_id):
        body_data = parse_body(request)
        body_data["id"] = team_id
        body = json.dumps(body_data)
        result = self.service.add_users_to_team(body)
        return JsonResponse(json.loads(result), status=200)

    @handle_exception
    def delete(self, request, team_id):
        body_data = parse_body(request)
        body_data["id"] = team_id
        body = json.dumps(body_data)
        result = self.service.remove_users_from_team(body)
        return JsonResponse(json.loads(result), status=200)


@method_decorator(csrf_exempt, name="dispatch")
class TeamBoardsView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def get(self, request, team_id):
        body = json.dumps({"id": team_id})
        result = self.service.list_boards(body)
        return JsonResponse(json.loads(result), safe=False)

    @handle_exception
    def post(self, request, team_id):
        body_data = parse_body(request)
        body_data["team_id"] = team_id
        body = json.dumps(body_data)
        result = self.service.create_board(body)
        return JsonResponse(json.loads(result), status=201)


@method_decorator(csrf_exempt, name="dispatch")
class BoardListView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def post(self, request):
        body = request.body.decode("utf-8")
        result = self.service.create_board(body)
        return JsonResponse(json.loads(result), status=201)


@method_decorator(csrf_exempt, name="dispatch")
class BoardDetailView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def get(self, request, board_id):
        body = json.dumps({"id": board_id})
        result = self.service.describe_board(body) if hasattr(self.service, 'describe_board') else json.dumps({"error": "Not implemented"})
        return JsonResponse(json.loads(result))

    @handle_exception
    def patch(self, request, board_id):
        return JsonResponse({"error": "Not implemented"}, status=501)


@method_decorator(csrf_exempt, name="dispatch")
class BoardCloseView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def post(self, request, board_id):
        body = json.dumps({"id": board_id})
        result = self.service.close_board(body)
        return JsonResponse(json.loads(result), status=200)


@method_decorator(csrf_exempt, name="dispatch")
class BoardTasksView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def post(self, request, board_id):
        body_data = parse_body(request)
        body_data["board_id"] = board_id
        body = json.dumps(body_data)
        result = self.service.add_task(body)
        return JsonResponse(json.loads(result), status=201)


@method_decorator(csrf_exempt, name="dispatch")
class TaskDetailView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def patch(self, request, task_id):
        body_data = parse_body(request)
        body_data["id"] = task_id
        body = json.dumps(body_data)
        result = self.service.update_task_status(body)
        return JsonResponse(json.loads(result), status=200)


@method_decorator(csrf_exempt, name="dispatch")
class BoardExportView(View):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = BoardService()

    @handle_exception
    def post(self, request, board_id):
        body = json.dumps({"id": board_id})
        result = self.service.export_board(body)
        return JsonResponse(json.loads(result), status=200)