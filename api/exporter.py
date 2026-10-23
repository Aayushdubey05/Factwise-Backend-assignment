import os
import re
import textwrap
from typing import List

from django.conf import settings

from .constants import EXPORT_DIR_NAME, TaskStatus
from .models import Board, Task
from .validators import format_datetime

WIDTH = 72
BAR_WIDTH = 30
SECTIONS = (
    (TaskStatus.OPEN, "TO DO"),
    (TaskStatus.IN_PROGRESS, "IN PROGRESS"),
    (TaskStatus.COMPLETE, "DONE"),
)


def _banner(text: str) -> List[str]:
    inner = WIDTH - 4
    return [
        "╔" + "═" * (WIDTH - 2) + "╗",
        f"║ {text[:inner]:<{inner}} ║",
        "╚" + "═" * (WIDTH - 2) + "╝",
    ]

def _progress(done: int, total: int) -> str:
    pct = int(done * 100 / total) if total else 0
    filled = int(BAR_WIDTH * pct / 100)
    bar = "█" * filled + "░" * (BAR_WIDTH - filled)
    return f"[{bar}] {pct}%  ({done}/{total} tasks complete)"


def _task_block(task: Task) -> List[str]:
    lines = [
        f"  ▸ {task.title}",
        f"      Assignee : {task.user.display_name} (@{task.user.name})",
        f"      Created  : {format_datetime(task.creation_time)}",
    ]
    if task.description:
        lines.append(
            textwrap.fill(
                task.description,
                width=WIDTH,
                initial_indent="      Details  : ",
                subsequent_indent=" " * 17,
            )
        )
    return lines




def render_board(board: Board, tasks: List[Task]) -> str:
    by_status = {s: [t for t in tasks if t.status == s] for s, _ in SECTIONS}
    done = len(by_status[TaskStatus.COMPLETE])
 
    lines = _banner(f"BOARD  ·  {board.name}")
    lines += [
        f"  Team        : {board.team.name}",
        f"  Status      : {board.status}",
        f"  Created     : {format_datetime(board.creation_time)}",
    ]
    if board.end_time:
        lines.append(f"  Closed      : {format_datetime(board.end_time)}")
    if board.description:
        lines.append(
            textwrap.fill(
                board.description,
                width=WIDTH,
                initial_indent="  Description : ",
                subsequent_indent=" " * 16,
            )
        )
    lines += ["", f"  PROGRESS  {_progress(done, len(tasks))}", ""]

    for status, title in SECTIONS:
        group = by_status[status]
        header = f"── {title} ({len(group)}) "
        lines.append(header + "─" * (WIDTH - len(header)))
        if not group:
            lines.append("  (no tasks)")
        for task in group:
            lines += _task_block(task)
            lines.append("")
        if not group:
            lines.append("")
 
    lines.append("─" * WIDTH)
    lines.append(f"  Total tasks: {len(tasks)}")
    return "\n".join(lines) + "\n"


def write_export(board: Board, tasks: List[Task]) -> str:
    out_dir = os.path.join(settings.BASE_DIR, EXPORT_DIR_NAME)
    os.makedirs(out_dir, exist_ok=True)
 
    slug = re.sub(r"[^A-Za-z0-9]+", "_", board.name).strip("_")[:40] or "board"
    filename = f"{slug}_{str(board.id)[:8]}.txt"
    with open(os.path.join(out_dir, filename), "w", encoding="utf-8") as fh:
        fh.write(render_board(board, tasks))
    return filename