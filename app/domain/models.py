from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from .enums import TaskStatus, TaskPriority, TaskCategory

class Task(BaseModel):
    id: Optional[str] = None
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    category: TaskCategory
    location_id: str = Field(..., min_length=1)
    location_path: Optional[str] = None
    status: TaskStatus = TaskStatus.NEW
    priority: TaskPriority = TaskPriority.MEDIUM
    
    # Пользователи
    created_by: str = Field(..., min_length=1)
    assigned_to: Optional[str] = None
    
    # Временные метки
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    assigned_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    due_date: Optional[datetime] = None
    
    # Вложения и оценка
    attachments: List[str] = Field(default_factory=list)
    rating: Optional[int] = Field(None, ge=1, le=5)
    rating_comment: Optional[str] = Field(None, max_length=500)
    rated_at: Optional[datetime] = None
    rated_by: Optional[str] = None
    
    # Дополнительные поля
    tags: List[str] = Field(default_factory=list)
    estimated_hours: Optional[float] = Field(None, ge=0)
    actual_hours: Optional[float] = Field(None, ge=0)
    
    @validator('rating')
    def validate_rating(cls, v):
        if v is not None and (v < 1 or v > 5):
            raise ValueError('Rating must be between 1 and 5')
        return v

    def can_transition_to(self, new_status: TaskStatus) -> bool:
        """
        Проверка возможности перехода в новый статус
        SOLID: SRP - модель отвечает только за свои данные и простую логику
        """
        from .business_rules import is_valid_status_transition
        return is_valid_status_transition(self.status, new_status)

    class Config:
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
        schema_extra = {
            "example": {
                "title": "Не работает розетка в аудитории",
                "description": "Розетка у доски не работает, нужен электрик",
                "category": "electrical",
                "location_id": "room_205",
                "priority": "high",
                "created_by": "user_123"
            }
        }

class TaskHistory(BaseModel):
    id: Optional[str] = None
    task_id: str = Field(..., min_length=1)
    action: str = Field(..., min_length=1)
    field: Optional[str] = None
    old_value: Optional[Any] = None
    new_value: Optional[Any] = None
    changed_by: str = Field(..., min_length=1)
    changed_at: datetime = Field(default_factory=datetime.now)
    comment: Optional[str] = Field(None, max_length=500)
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat() if v else None
        }
        schema_extra = {
            "example": {
                "task_id": "T-2024-00123",
                "action": "status_changed",
                "field": "status", 
                "old_value": "new",
                "new_value": "in_progress",
                "changed_by": "user_456",
                "comment": "Начал работу над заявкой"
            }
        }