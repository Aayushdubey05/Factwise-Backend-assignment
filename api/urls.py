from django.urls import path
from . import views

urlpatterns = [
    path("users/", views.UserListView.as_view(), name="user-list"),
    path("users/<str:user_id>/", views.UserDetailView.as_view(), name="user-detail"),
    path("users/<str:user_id>/teams/", views.UserTeamsView.as_view(), name="user-teams"),

    path("teams/", views.TeamListView.as_view(), name="team-list"),
    path("teams/<str:team_id>/", views.TeamDetailView.as_view(), name="team-detail"),
    path("teams/<str:team_id>/members/", views.TeamMembersView.as_view(), name="team-members"),
    path("teams/<str:team_id>/boards/", views.TeamBoardsView.as_view(), name="team-boards"),

    path("boards/", views.BoardListView.as_view(), name="board-list"),
    path("boards/<str:board_id>/", views.BoardDetailView.as_view(), name="board-detail"),
    path("boards/<str:board_id>/close/", views.BoardCloseView.as_view(), name="board-close"),
    path("boards/<str:board_id>/tasks/", views.BoardTasksView.as_view(), name="board-tasks"),
    path("boards/<str:board_id>/export/", views.BoardExportView.as_view(), name="board-export"),

    path("tasks/<str:task_id>/", views.TaskDetailView.as_view(), name="task-detail"),
]