"""
Domain layer for task management.
SOLID: Clear separation of concerns
"""

from .enums import TaskStatus, TaskPriority, TaskCategory
from .models import Task, TaskHistory
from .services import TaskService
from .business_rules import (
    is_valid_status_transition, 
    get_allowed_transitions,
    can_assign_task,
    can_start_task,
    can_complete_task,
    can_close_task,
    can_reject_task
)

__all__ = [
    'TaskStatus', 'TaskPriority', 'TaskCategory',
    'Task', 'TaskHistory',
    'TaskService',
    'is_valid_status_transition', 'get_allowed_transitions',
    'can_assign_task', 'can_start_task', 'can_complete_task',
    'can_close_task', 'can_reject_task'
]