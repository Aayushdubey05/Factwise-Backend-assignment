import uuid
from django.db import models
from django.utils import timezone

from .constants import (
    BoardStatus,
    TaskStatus,
    MAX_USER_NAME_LEN,
    MAX_USER_DISPLAY_NAME_LEN_UPDATE,
    MAX_TEAM_NAME_LEN,
    MAX_TEAM_DESC_LEN,
    MAX_BOARD_NAME_LEN,
    MAX_BOARD_DESC_LEN,
    MAX_TASK_TITLE_LEN,
    MAX_TASK_DESC_LEN,
)

class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=MAX_USER_NAME_LEN, unique=True)
    display_name = models.CharField(max_length=MAX_USER_DISPLAY_NAME_LEN_UPDATE)
    creation_time = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

class Team(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=MAX_TEAM_NAME_LEN, unique=True)
    description = models.CharField(max_length=MAX_TEAM_DESC_LEN, blank=True, default="")
    admin = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="administered_teams"
    )
    members = models.ManyToManyField(
        User, through="TeamMember", related_name="teams"
    )
    creation_time = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

class TeamMember(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["team", "user"], name="uniq_team_member"
            )
        ]
        indexes = [models.Index(fields=["user"])]


class Board(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="boards")
    name = models.CharField(max_length=MAX_BOARD_NAME_LEN)
    description = models.CharField(
        max_length=MAX_BOARD_DESC_LEN, blank=True, default=""
    )
    status = models.CharField(
        max_length=10, choices=BoardStatus.CHOICES, default=BoardStatus.OPEN
    )
    creation_time = models.DateTimeField(default=timezone.now)
    end_time = models.DateTimeField(null=True, blank=True)
 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["team", "name"], name="uniq_board_name_per_team"
            )
        ]
        indexes = [models.Index(fields=["team", "status"])]  # list_boards
 
    def __str__(self):
        return f"{self.name} ({self.status})"


class Task(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    board = models.ForeignKey(Board, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=MAX_TASK_TITLE_LEN)
    description = models.CharField(
        max_length=MAX_TASK_DESC_LEN, blank=True, default=""
    )
    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="assigned_tasks"
    )
    status = models.CharField(
        max_length=12, choices=TaskStatus.CHOICES, default=TaskStatus.OPEN
    )
    creation_time = models.DateTimeField(default=timezone.now)
 
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["board", "title"], name="uniq_task_title_per_board"
            )
        ]
        indexes = [models.Index(fields=["board", "status"])]  # close_board
 
    def __str__(self):
        return f"{self.title} [{self.status}]"