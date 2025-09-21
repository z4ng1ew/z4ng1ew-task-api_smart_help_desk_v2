from fastapi import APIRouter, HTTPException, status, Depends, Header, Query
from ..domain.services import TaskService
from ..domain.repositories import TaskFilter
from ..domain.models import TaskStatus, TaskCategory, TaskPriority
from .schemas import (
    TaskCreate, TaskUpdate, TaskResponse, TaskListResponse,
    StatusChangeRequest, AssignTaskRequest, TaskRatingRequest,
    TaskFilterRequest, TaskHistoryResponse, TaskHistoryListResponse,
    TaskStatisticsResponse, CompleteTaskRequest, RejectTaskRequest
)
from typing import List, Optional
from .dependencies import get_task_service

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])

# Вспомогательная функция для извлечения user_id из заголовков
def get_current_user_id(x_user_id: Optional[str] = Header(None)) -> str:
    """Извлекает ID пользователя из заголовка (должен устанавливаться API Gateway)"""
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User ID not found in headers"
        )
    return x_user_id

# ===== БАЗОВЫЕ ОПЕРАЦИИ CRUD =====

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task: TaskCreate,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Создание новой заявки"""
    try:
        # Конвертируем схему в доменную модель
        from ..domain.models import Task
        task_domain = Task(**task.dict())
        
        created_task = await service.create_task(task_domain, current_user)
        return created_task
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating task: {str(e)}"
        )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Получение заявки по ID"""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"Getting task with ID: '{task_id}' for user: '{current_user}'")
        
        task = await service.get_task(task_id)
        
        if not task:
            logger.info(f"Task not found: '{task_id}'")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        logger.info(f"Task found: '{task.task_number or task.id}'")
        return task
        
    except HTTPException:
        # Пробрасываем HTTPException дальше без изменений
        raise
    except ValueError as e:
        logger.error(f"ValueError in get_task for ID '{task_id}': {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid task ID format: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_task endpoint for ID '{task_id}': {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred while fetching the task."
        )



@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    task_update: TaskUpdate,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Обновление заявки"""
    try:
        # Получаем существующую заявку
        existing_task = await service.get_task(task_id)
        if not existing_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        # TODO: проверка прав на изменение (автор заявки или диспетчер)
        # Обновляем только переданные поля
        update_data = task_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(existing_task, field, value)
        updated_task = await service.update_task(task_id, existing_task, current_user)
        if not updated_task: # На случай, если update_task в сервисе вернул None
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found after update"
            )
        return updated_task
    except HTTPException: # Пропускаем HTTPException дальше
        raise
    except ValueError as e: # Конкретная ошибка, например, валидация
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        print(f"Unexpected error in update_task endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An internal server error occurred while updating the task."
        )

# ... (остальные функции)

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: str,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Удаление заявки"""
    try:
        # TODO: проверка прав на удаление (только администраторы)
        
        deleted = await service.delete_task(task_id, current_user)
        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        return None
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting task: {str(e)}"
        )

# ===== СПИСКИ И ФИЛЬТРАЦИЯ =====


@router.get("/", response_model=TaskListResponse)
async def list_tasks(
    # Изменяем типы параметров Query для сложных Enum/List[Enum]
    # FastAPI/Pydantic могут испытывать трудности с генерацией OpenAPI для List[Enum] напрямую
    # Поэтому используем List[str] и преобразуем внутри
    status: Optional[List[str]] = Query(None), # Изменено с Optional[List[TaskStatus]]
    category: Optional[List[str]] = Query(None), # Изменено с Optional[List[TaskCategory]]
    priority: Optional[List[str]] = Query(None), # Изменено с Optional[List[TaskPriority]]
    created_by: Optional[str] = Query(None),
    assigned_to: Optional[str] = Query(None),
    location_id: Optional[str] = Query(None),
    created_from: Optional[str] = Query(None),
    created_to: Optional[str] = Query(None),
    search_text: Optional[str] = Query(None),
    tags: Optional[List[str]] = Query(None),
    rating_min: Optional[int] = Query(None, ge=1, le=5),
    rating_max: Optional[int] = Query(None, ge=1, le=5),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    sort_by: str = Query("created_at"), # Убедись, что в schemas.py используется pattern вместо regex
    sort_order: str = Query("desc"),   # Убедись, что в schemas.py используется pattern вместо regex

    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Получение списка заявок с фильтрацией и пагинацией"""
    try:
        # Преобразуем строковые значения обратно в Enum
        # Это нужно, потому что TaskFilter и репозиторий ожидают Enum
        status_enums = None
        category_values = category # category остается списком строк, если domain/models.py TaskCategory это str
        priority_enums = None

        if status:
            try:
                # Преобразуем каждую строку в TaskStatus Enum
                status_enums = [TaskStatus(s) for s in status]
            except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status value provided: {str(e)}. Valid values are: {[s.value for s in TaskStatus]}"
                )

        # TaskCategory и TaskPriority определены как str в models.py, поэтому преобразование не обязательно
        # Но если бы они были Enum, нужно было бы аналогично:
        # if category:
        #     try:
        #         category_enums = [TaskCategory(c) for c in category]
        #         category_values = category_enums
        #     except ValueError as e:
        #         raise HTTPException(...) 

        if priority:
             try:
                # Преобразуем каждую строку в TaskPriority Enum
                priority_enums = [TaskPriority(p) for p in priority]
             except ValueError as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid priority value provided: {str(e)}. Valid values are: {[p.value for p in TaskPriority]}"
                )


        # Создаем фильтр, передавая преобразованные значения
        task_filter = TaskFilter(
            status=status_enums, # Передаем преобразованные Enum или None
            category=category_values, # Передаем как есть (список строк)
            priority=priority_enums, # Передаем преобразованные Enum или None
            created_by=created_by,
            assigned_to=assigned_to,
            location_id=location_id,
            created_from=created_from,
            created_to=created_to,
            search_text=search_text,
            tags=tags,
            rating_min=rating_min,
            rating_max=rating_max,
            limit=limit,
            offset=offset,
            sort_by=sort_by,
            sort_order=sort_order
        )

        tasks, total = await service.list_tasks(task_filter)

        return TaskListResponse(
            items=tasks,
            total=total,
            limit=limit,
            offset=offset,
            has_next=offset + limit < total,
            has_prev=offset > 0
        )

    except HTTPException: # Пробрасываем наши HTTPException без изменений
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error listing tasks: {str(e)}"
        )

# ... (остальные функции и setup_routes остаются без изменений)


@router.get("/my/tasks", response_model=List[TaskResponse])
async def get_my_tasks(
    include_created: bool = Query(True, description="Включить созданные мной заявки"),
    include_assigned: bool = Query(True, description="Включить назначенные на меня заявки"),
    limit: int = Query(20, ge=1, le=100),
    
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Получение моих заявок (созданные мной или назначенные на меня)"""
    try:
        tasks = await service.get_my_tasks(
            current_user, 
            include_created, 
            include_assigned, 
            limit
        )
        return tasks
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting my tasks: {str(e)}"
        )

# ===== ОПЕРАЦИИ СО СТАТУСАМИ =====

@router.patch("/{task_id}/status", response_model=TaskResponse)
async def change_status(
    task_id: str,
    status_request: StatusChangeRequest,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Изменение статуса заявки"""
    try:
        updated_task = await service.change_status(
            task_id,
            status_request.status,
            current_user,
            status_request.comment
        )
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error changing status: {str(e)}"
        )

@router.patch("/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    task_id: str,
    assign_request: AssignTaskRequest,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Назначение исполнителя заявки"""
    try:
        updated_task = await service.assign_task(
            task_id,
            assign_request.assigned_to,
            current_user,
            assign_request.comment
        )
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error assigning task: {str(e)}"
        )

# ===== БЫСТРЫЕ ДЕЙСТВИЯ =====

@router.post("/{task_id}/start", response_model=TaskResponse)
async def start_task(
    task_id: str,
    comment: Optional[str] = None,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Начать работу над заявкой (перевести в статус 'в работе')"""
    try:
        updated_task = await service.start_task(task_id, current_user, comment)
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error starting task: {str(e)}"
        )

@router.post("/{task_id}/complete", response_model=TaskResponse)
async def complete_task(
    task_id: str,
    complete_request: CompleteTaskRequest,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Завершить работу над заявкой"""
    try:
        updated_task = await service.complete_task(
            task_id,
            current_user,
            complete_request.actual_hours,
            complete_request.comment
        )
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error completing task: {str(e)}"
        )

@router.post("/{task_id}/close", response_model=TaskResponse)
async def close_task(
    task_id: str,
    comment: Optional[str] = None,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Закрыть заявку (финальное подтверждение)"""
    try:
        updated_task = await service.close_task(task_id, current_user, comment)
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error closing task: {str(e)}"
        )

@router.post("/{task_id}/reject", response_model=TaskResponse)
async def reject_task(
    task_id: str,
    reject_request: RejectTaskRequest,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Отклонить заявку с обязательным указанием причины"""
    try:
        updated_task = await service.reject_task(
            task_id,
            current_user,
            reject_request.comment
        )
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error rejecting task: {str(e)}"
        )

# ===== ОЦЕНКА И РЕЙТИНГ =====

@router.post("/{task_id}/rating", response_model=TaskResponse)
async def rate_task(
    task_id: str,
    rating_request: TaskRatingRequest,
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Оценить выполненную заявку (доступно заявителю и руководству)"""
    try:
        updated_task = await service.rate_task(
            task_id,
            rating_request.rating,
            rating_request.comment,
            current_user
        )
        
        if not updated_task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        return updated_task
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error rating task: {str(e)}"
        )

# ===== ИСТОРИЯ И АУДИТ =====

@router.get("/{task_id}/history", response_model=TaskHistoryListResponse)
async def get_task_history(
    task_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Получение истории изменений заявки"""
    try:
        # Проверяем существование заявки
        task = await service.get_task(task_id)
        if not task:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Task not found"
            )
        
        # TODO: проверка прав доступа к истории
        
        history_records, total = await service.get_task_history(task_id, limit, offset)
        
        return TaskHistoryListResponse(
            items=history_records,
            total=total,
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting task history: {str(e)}"
        )

@router.get("/history/user/{user_id}", response_model=TaskHistoryListResponse)
async def get_user_history(
    user_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Получение истории действий пользователя"""
    try:
        # TODO: проверка прав (только администраторы или сам пользователь)
        
        history_records, total = await service.get_user_history(user_id, limit, offset)
        
        return TaskHistoryListResponse(
            items=history_records,
            total=total,
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting user history: {str(e)}"
        )

# ===== АНАЛИТИКА И СТАТИСТИКА =====

@router.get("/statistics", response_model=TaskStatisticsResponse)
async def get_statistics(
    date_from: Optional[str] = Query(None, description="Дата от (ISO format)"),
    date_to: Optional[str] = Query(None, description="Дата до (ISO format)"),
    service: TaskService = Depends(get_task_service),
    current_user: str = Depends(get_current_user_id)
):
    """Получение статистики по заявкам"""
    try:
        filters = {}
        if date_from:
            filters["date_from"] = date_from
        if date_to:
            filters["date_to"] = date_to
        
        stats = await service.get_statistics(filters)
        return TaskStatisticsResponse(**stats)
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error getting statistics: {str(e)}"
        )

# ===== СЛУЖЕБНЫЕ ENDPOINTS =====

def setup_routes(app):
    """Подключение роутеров к приложению"""
    app.include_router(router)

    @app.get("/health")
    async def health_check():
        return {"status": "healthy", "service": "task-service"}

    @app.get("/")
    async def root():
        return {
            "service": "Task Service",
            "version": "1.0.0",
            "description": "Service for managing tasks and requests",
            "endpoints": {
                "tasks": "/api/v1/tasks",
                "health": "/health",
                "docs": "/docs"
            }
        }