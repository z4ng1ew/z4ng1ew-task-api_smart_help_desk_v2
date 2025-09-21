from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from ..domain.models import TaskStatus, TaskPriority, TaskCategory

# Схемы для создания заявок
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    category: TaskCategory
    location_id: str = Field(..., min_length=1)
    location_path: Optional[str] = None
    priority: TaskPriority = TaskPriority.MEDIUM
    tags: List[str] = Field(default_factory=list)
    estimated_hours: Optional[float] = Field(None, ge=0)
    attachments: List[str] = Field(default_factory=list)

    class Config:
        schema_extra = {
            "example": {
                "title": "Не работает розетка в аудитории 205",
                "description": "Розетка у доски не работает, нужен электрик",
                "category": "electrical",
                "location_id": "room_205",
                "location_path": "Главный корпус / 2 этаж / Аудитория 205",
                "priority": "high",
                "tags": ["срочно", "электрика"],
                "estimated_hours": 1.0,
                "attachments": ["file_123"]
            }
        }

# Схемы для обновления заявок
class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    category: Optional[TaskCategory] = None
    location_id: Optional[str] = None
    location_path: Optional[str] = None
    priority: Optional[TaskPriority] = None
    tags: Optional[List[str]] = None
    estimated_hours: Optional[float] = Field(None, ge=0)
    actual_hours: Optional[float] = Field(None, ge=0)
    attachments: Optional[List[str]] = None

    class Config:
        schema_extra = {
            "example": {
                "title": "Обновленное название заявки",
                "description": "Обновленное описание",
                "priority": "medium",
                "actual_hours": 1.5
            }
        }



# Схемы ответов
class TaskResponse(BaseModel):
    id: str
    task_number: Optional[str] = None
    title: str
    description: Optional[str] = None
    category: TaskCategory
    location_id: str
    location_path: Optional[str] = None
    status: TaskStatus
    priority: TaskPriority
    created_by: str
    assigned_to: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    due_date: Optional[datetime] = None
    attachments: List[str] = []
    rating: Optional[int] = None
    rating_comment: Optional[str] = None
    rated_at: Optional[datetime] = None
    rated_by: Optional[str] = None
    tags: List[str] = []
    estimated_hours: Optional[float] = None
    actual_hours: Optional[float] = None

    class Config:
        # Используем json_encoders для определения способа сериализации datetime
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
        # json_schema_extra используется для добавления примеров или изменения схемы JSON
        json_schema_extra = {
            "example": {
                "id": "507f1f77bcf86cd799439011",
                "task_number": "T-2024-00123",
                "title": "Не работает розетка в аудитории 205",
                "description": "Розетка у доски не работает",
                "category": "electrical",
                "location_id": "room_205",
                "location_path": "Главный корпус / 2 этаж / Аудитория 205",
                "status": "new",
                "priority": "high",
                "created_by": "user_123",
                "assigned_to": None,
                "created_at": "2024-01-18T10:30:00",
                "updated_at": "2024-01-18T10:30:00"
                # Добавьте остальные поля примера
            }
        }



# Схемы для изменения статуса
class StatusChangeRequest(BaseModel):
    status: TaskStatus
    comment: Optional[str] = Field(None, max_length=500)

    class Config:
        schema_extra = {
            "example": {
                "status": "in_progress",
                "comment": "Начинаю работу над заявкой"
            }
        }

# Схемы для назначения исполнителя
class AssignTaskRequest(BaseModel):
    assigned_to: str = Field(..., min_length=1)
    comment: Optional[str] = Field(None, max_length=500)

    class Config:
        schema_extra = {
            "example": {
                "assigned_to": "executor_456",
                "comment": "Назначаю электрика Петрова И.И."
            }
        }

# Схемы для оценки заявки
class TaskRatingRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(None, max_length=500)

    class Config:
        schema_extra = {
            "example": {
                "rating": 5,
                "comment": "Отличная работа, все сделано быстро и качественно"
            }
        }

# Схемы для фильтрации
class TaskFilterRequest(BaseModel):
    status: Optional[List[TaskStatus]] = None
    category: Optional[List[TaskCategory]] = None
    priority: Optional[List[TaskPriority]] = None
    created_by: Optional[str] = None
    assigned_to: Optional[str] = None
    location_id: Optional[str] = None
    created_from: Optional[datetime] = None
    created_to: Optional[datetime] = None
    search_text: Optional[str] = Field(None, max_length=100)
    tags: Optional[List[str]] = None
    rating_min: Optional[int] = Field(None, ge=1, le=5)
    rating_max: Optional[int] = Field(None, ge=1, le=5)
    limit: int = Field(20, ge=1, le=100)
    offset: int = Field(0, ge=0)
    sort_by: str = Field("created_at", pattern="^(created_at|updated_at|priority|status|due_date)$")
    sort_order: str = Field("desc", pattern="^(asc|desc)$")

    @validator('rating_min', 'rating_max')
    def validate_rating(cls, v):
        if v is not None and (v < 1 or v > 5):
            raise ValueError('Rating must be between 1 and 5')
        return v

    class Config:
        schema_extra = {
            "example": {
                "status": ["new", "assigned"],
                "category": ["electrical"],
                "priority": ["high", "critical"],
                "search_text": "розетка",
                "limit": 20,
                "offset": 0,
                "sort_by": "created_at",
                "sort_order": "desc"
            }
        }

# Схемы для списков с пагинацией
class TaskListResponse(BaseModel):
    items: List[TaskResponse]
    total: int
    limit: int
    offset: int
    has_next: bool
    has_prev: bool

    @validator('has_next')
    def calculate_has_next(cls, v, values):
        if 'total' in values and 'limit' in values and 'offset' in values:
            return values['offset'] + values['limit'] < values['total']
        return False

    @validator('has_prev')
    def calculate_has_prev(cls, v, values):
        if 'offset' in values:
            return values['offset'] > 0
        return False

# Схемы для истории
class TaskHistoryResponse(BaseModel):
    id: str
    task_id: str
    action: str
    field: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    changed_by: str
    changed_at: datetime
    comment: Optional[str] = None

    class Config:
        # json_encoders для сериализации datetime
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        # json_schema_extra для примеров
        json_schema_extra = {
            "example": {
                "id": "hist_123",
                "task_id": "T-2024-00123",
                "action": "status_changed",
                "field": "status",
                "old_value": "new",
                "new_value": "assigned",
                "changed_by": "dispatcher_001",
                "changed_at": "2024-01-18T11:00:00",
                "comment": "Назначена электрику Петрову И.И."
            }
        }

class TaskHistoryListResponse(BaseModel):
    items: List[TaskHistoryResponse]
    total: int
    limit: int
    offset: int

# Схемы для статистики
class TaskStatisticsResponse(BaseModel):
    total_tasks: int
    new_tasks: int
    assigned_tasks: int
    in_progress_tasks: int
    completed_tasks: int
    closed_tasks: int
    rejected_tasks: int
    avg_rating: Optional[float] = None
    total_rated: int

    class Config:
        schema_extra = {
            "example": {
                "total_tasks": 150,
                "new_tasks": 5,
                "assigned_tasks": 12,
                "in_progress_tasks": 8,
                "completed_tasks": 3,
                "closed_tasks": 120,
                "rejected_tasks": 2,
                "avg_rating": 4.2,
                "total_rated": 95
            }
        }

# Схемы для быстрых действий
class CompleteTaskRequest(BaseModel):
    comment: Optional[str] = Field(None, max_length=500)
    actual_hours: Optional[float] = Field(None, ge=0)

    class Config:
        schema_extra = {
            "example": {
                "comment": "Розетка отремонтирована, все работает",
                "actual_hours": 1.5
            }
        }

class RejectTaskRequest(BaseModel):
    comment: str = Field(..., min_length=1, max_length=500)

    class Config:
        schema_extra = {
            "example": {
                "comment": "Невозможно выполнить - нет необходимых материалов"
            }
        }