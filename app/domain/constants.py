from .enums import TaskStatus

# Валидные переходы статусов
STATUS_TRANSITIONS = {
    TaskStatus.NEW: [TaskStatus.ASSIGNED, TaskStatus.REJECTED],
    TaskStatus.ASSIGNED: [TaskStatus.IN_PROGRESS, TaskStatus.REJECTED],
    TaskStatus.IN_PROGRESS: [TaskStatus.COMPLETED, TaskStatus.REJECTED],
    TaskStatus.COMPLETED: [TaskStatus.CLOSED, TaskStatus.IN_PROGRESS],  # можно вернуть в работу
    TaskStatus.CLOSED: [],  # финальный статус
    TaskStatus.REJECTED: [TaskStatus.NEW]  # можно переоткрыть
}