from .repositories import TaskRepository, TaskHistoryRepository, TaskFilter
from .models import Task, TaskHistory
from .enums import TaskStatus
from .business_rules import (
    is_valid_status_transition, 
    can_assign_task, 
    can_start_task, 
    can_complete_task, 
    can_close_task, 
    can_reject_task
)
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid

class TaskService:
    def __init__(self, task_repository: TaskRepository, history_repository: TaskHistoryRepository):
        self.task_repository = task_repository
        self.history_repository = history_repository

    async def create_task(self, task: Task, created_by: str) -> Task:
        """Создание новой заявки с записью в историю"""
        task.created_by = created_by
        task.status = TaskStatus.NEW
        task.created_at = datetime.now()
        task.updated_at = datetime.now()
        
        task_number = await self._generate_task_number()
        created_task = await self.task_repository.create_task(task)
        
        history = TaskHistory(
            task_id=created_task.id,
            action="task_created",
            new_value=TaskStatus.NEW.value,
            changed_by=created_by,
            comment=f"Заявка создана: {task.title}"
        )
        await self.history_repository.create_history_record(history)
        
        return created_task

    async def get_task(self, task_id: str) -> Optional[Task]:
        """Получение заявки по ID"""
        return await self.task_repository.get_task(task_id)

    async def update_task(self, task_id: str, task: Task, updated_by: str) -> Optional[Task]:
        """Обновление заявки с записью изменений в историю"""
        existing_task = await self.task_repository.get_task(task_id)
        if not existing_task:
            return None
        
        changes = []
        if task.title != existing_task.title:
            changes.append(("title", existing_task.title, task.title))
        if task.description != existing_task.description:
            changes.append(("description", existing_task.description, task.description))
        if task.priority != existing_task.priority:
            changes.append(("priority", existing_task.priority, task.priority))
        if task.location_id != existing_task.location_id:
            changes.append(("location_id", existing_task.location_id, task.location_id))
        if task.category != existing_task.category:
            changes.append(("category", existing_task.category, task.category))
        
        task.updated_at = datetime.now()
        updated_task = await self.task_repository.update_task(task_id, task)
        
        for field, old_val, new_val in changes:
            history = TaskHistory(
                task_id=task_id,
                action="field_updated",
                field=field,
                old_value=old_val,
                new_value=new_val,
                changed_by=updated_by
            )
            await self.history_repository.create_history_record(history)
        
        return updated_task

    async def delete_task(self, task_id: str, deleted_by: str) -> bool:
        """Удаление заявки с записью в историю"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return False
        
        history = TaskHistory(
            task_id=task_id,
            action="task_deleted",
            old_value=task.status.value,
            changed_by=deleted_by,
            comment="Заявка удалена"
        )
        await self.history_repository.create_history_record(history)
        
        return await self.task_repository.delete_task(task_id)

    async def list_tasks(self, task_filter: TaskFilter) -> tuple[List[Task], int]:
        """Получение списка заявок с фильтрацией"""
        return await self.task_repository.list_tasks(task_filter)

    async def change_status(self, task_id: str, new_status: TaskStatus, changed_by: str, comment: Optional[str] = None) -> Optional[Task]:
        """Изменение статуса заявки с валидацией переходов"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
        
        if not is_valid_status_transition(task.status, new_status):
            raise ValueError(f"Неверный переход статуса: {task.status} -> {new_status}")
        
        return await self.task_repository.change_status(task_id, new_status, changed_by, comment)

    async def assign_task(self, task_id: str, assigned_to: str, assigned_by: str, comment: Optional[str] = None) -> Optional[Task]:
        """Назначение исполнителя заявки"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
        
        if not can_assign_task(task.status):
            raise ValueError(f"Нельзя назначить задачу в статусе {task.status}")
        
        if task.status == TaskStatus.NEW:
            return await self.task_repository.change_status(task_id, TaskStatus.ASSIGNED, assigned_by, comment or "Заявка назначена исполнителю")
        
        return await self.task_repository.assign_task(task_id, assigned_to, assigned_by, comment)

    async def start_task(self, task_id: str, started_by: str, comment: Optional[str] = None) -> Optional[Task]:
        """Начало работы над заявкой"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
            
        if not can_start_task(task.status):
            raise ValueError(f"Нельзя начать задачу в статусе {task.status}")
            
        return await self.change_status(task_id, TaskStatus.IN_PROGRESS, started_by, comment or "Начата работа над заявкой")

    async def complete_task(self, task_id: str, completed_by: str, actual_hours: Optional[float] = None, comment: Optional[str] = None) -> Optional[Task]:
        """Завершение работы над заявкой"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
            
        if not can_complete_task(task.status):
            raise ValueError(f"Нельзя завершить задачу в статусе {task.status}")
        
        task = await self.change_status(task_id, TaskStatus.COMPLETED, completed_by, comment or "Работа завершена")
        
        if task and actual_hours:
            task.actual_hours = actual_hours
            task = await self.task_repository.update_task(task_id, task)
        
        return task

    async def close_task(self, task_id: str, closed_by: str, comment: Optional[str] = None) -> Optional[Task]:
        """Закрытие заявки"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
            
        if not can_close_task(task.status):
            raise ValueError(f"Нельзя закрыть задачу в статусе {task.status}")
            
        return await self.change_status(task_id, TaskStatus.CLOSED, closed_by, comment or "Заявка закрыта")

    async def reject_task(self, task_id: str, rejected_by: str, comment: str) -> Optional[Task]:
        """Отклонение заявки"""
        if not comment:
            raise ValueError("При отклонении заявки обязательно указать причину")
        
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
            
        if not can_reject_task(task.status):
            raise ValueError(f"Нельзя отклонить задачу в статусе {task.status}")
        
        return await self.change_status(task_id, TaskStatus.REJECTED, rejected_by, comment)

    async def rate_task(self, task_id: str, rating: int, comment: Optional[str], rated_by: str) -> Optional[Task]:
        """Оценка выполненной заявки"""
        task = await self.task_repository.get_task(task_id)
        if not task:
            return None
        
        if task.status not in [TaskStatus.COMPLETED, TaskStatus.CLOSED]:
            raise ValueError("Оценить можно только завершенные заявки")
        
        if task.created_by != rated_by:
            # TODO: добавить проверку роли руководителя
            pass
        
        return await self.task_repository.rate_task(task_id, rating, comment, rated_by)

    async def get_task_history(self, task_id: str, limit: int = 50, offset: int = 0) -> tuple[List[TaskHistory], int]:
        """Получение истории изменений заявки"""
        return await self.history_repository.get_task_history(task_id, limit, offset)

    async def get_user_history(self, user_id: str, limit: int = 50, offset: int = 0) -> tuple[List[TaskHistory], int]:
        """Получение истории действий пользователя"""
        return await self.history_repository.get_user_history(user_id, limit, offset)

    async def get_statistics(self, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Получение статистики по заявкам"""
        return await self.task_repository.get_task_statistics(filters)

    async def get_my_tasks(self, user_id: str, include_created: bool = True, include_assigned: bool = True, limit: int = 20) -> List[Task]:
        """Получение заявок пользователя"""
        task_filter = TaskFilter(limit=limit)
        
        if include_created and include_assigned:
            created_filter = TaskFilter(created_by=user_id, limit=limit//2)
            assigned_filter = TaskFilter(assigned_to=user_id, limit=limit//2)
            
            created_tasks, _ = await self.task_repository.list_tasks(created_filter)
            assigned_tasks, _ = await self.task_repository.list_tasks(assigned_filter)
            
            all_tasks = {task.id: task for task in created_tasks + assigned_tasks}
            return list(all_tasks.values())[:limit]
        elif include_created:
            task_filter.created_by = user_id
        elif include_assigned:
            task_filter.assigned_to = user_id
        else:
            return []
        
        tasks, _ = await self.task_repository.list_tasks(task_filter)
        return tasks

    async def _generate_task_number(self) -> str:
        """Генерация номера заявки"""
        current_year = datetime.now().year
        return f"T-{current_year}-{str(uuid.uuid4())[:8].upper()}"