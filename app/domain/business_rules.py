"""
Business rules and validation logic for tasks.
SOLID: SRP - separate business rules from models and services
"""

from .enums import TaskStatus
from .constants import STATUS_TRANSITIONS

def is_valid_status_transition(from_status: TaskStatus, to_status: TaskStatus) -> bool:
    """
    Проверка валидности перехода статуса
    SOLID: OCP - легко расширять правила переходов
    """
    return to_status in STATUS_TRANSITIONS.get(from_status, [])

def get_allowed_transitions(current_status: TaskStatus) -> list:
    """
    Получение списка допустимых переходов из текущего статуса
    """
    return STATUS_TRANSITIONS.get(current_status, [])

def can_assign_task(task_status: TaskStatus) -> bool:
    """
    Проверка возможности назначения задачи
    """
    return task_status in [TaskStatus.NEW, TaskStatus.ASSIGNED]

def can_start_task(task_status: TaskStatus) -> bool:
    """
    Проверка возможности начала работы над задачей
    """
    return task_status in [TaskStatus.ASSIGNED, TaskStatus.NEW]

def can_complete_task(task_status: TaskStatus) -> bool:
    """
    Проверка возможности завершения задачи
    """
    return task_status == TaskStatus.IN_PROGRESS

def can_close_task(task_status: TaskStatus) -> bool:
    """
    Проверка возможности закрытия задачи
    """
    return task_status == TaskStatus.COMPLETED

def can_reject_task(task_status: TaskStatus) -> bool:
    """
    Проверка возможности отклонения задачи
    """
    return task_status in [TaskStatus.NEW, TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS]