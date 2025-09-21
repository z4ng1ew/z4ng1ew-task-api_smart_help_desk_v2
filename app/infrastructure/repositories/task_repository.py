"""Репозиторий для работы с заявками"""

from motor.motor_asyncio import AsyncIOMotorDatabase
from app.domain.repositories import TaskRepository, TaskFilter
from app.domain.models import Task, TaskStatus
from typing import List, Optional, Dict, Any
from bson import ObjectId
from datetime import datetime
import pymongo
import logging

logger = logging.getLogger(__name__)

class MongoTaskRepository(TaskRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.tasks
        self.db = db

    async def create_task(self, task: Task) -> Task:
        """Создание новой заявки"""
        task_dict = task.dict(exclude={"id"})
        
        # Генерируем уникальный номер заявки
        year = datetime.now().year
        counter_doc = await self.db.counters.find_one_and_update(
            {"_id": f"task_{year}"},
            {"$inc": {"seq": 1}},
            upsert=True,
            return_document=pymongo.ReturnDocument.AFTER
        )
        
        task_number = f"T-{year}-{counter_doc['seq']:05d}"
        task_dict["task_number"] = task_number
        
        result = await self.collection.insert_one(task_dict)
        task.id = str(result.inserted_id)
        return task

    async def get_task(self, task_id: str) -> Optional[Task]:
        """Получение заявки по ID"""
        try:
            task_doc = None
            
            if ObjectId.is_valid(task_id):
                # Если это валидный ObjectId, ищем по _id
                logger.info(f"Searching task by ObjectId: {task_id}")
                task_doc = await self.collection.find_one({"_id": ObjectId(task_id)})
            else:
                # Если не ObjectId, ищем по номеру заявки
                logger.info(f"Searching task by task_number: {task_id}")
                task_doc = await self.collection.find_one({"task_number": task_id})
            
            if task_doc:
                # Преобразуем ObjectId в строку
                task_doc["id"] = str(task_doc.pop("_id"))
                logger.info(f"Task found: {task_doc.get('task_number', 'No number')}")
                return Task(**task_doc)
            else:
                logger.info(f"Task not found: {task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error in get_task for ID '{task_id}': {str(e)}", exc_info=True)
            return None

    async def update_task(self, task_id: str, task: Task) -> Optional[Task]:
        """Обновление заявки"""
        try:
            if not ObjectId.is_valid(task_id):
                logger.warning(f"Invalid ObjectId for update: {task_id}")
                return None
            
            task_dict = task.dict(exclude={"id"})
            task_dict["updated_at"] = datetime.now()
            
            result = await self.collection.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": task_dict}
            )
            
            if result.modified_count:
                return await self.get_task(task_id)
            else:
                logger.warning(f"No document was modified for task_id: {task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error in update_task for ID '{task_id}': {str(e)}", exc_info=True)
            return None

    async def delete_task(self, task_id: str) -> bool:
        """Удаление заявки"""
        try:
            if not ObjectId.is_valid(task_id):
                logger.warning(f"Invalid ObjectId for delete: {task_id}")
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(task_id)})
            success = result.deleted_count > 0
            
            if success:
                logger.info(f"Task deleted successfully: {task_id}")
            else:
                logger.warning(f"No task found to delete: {task_id}")
                
            return success
        except Exception as e:
            logger.error(f"Error in delete_task for ID '{task_id}': {str(e)}", exc_info=True)
            return False

    async def list_tasks(self, task_filter: TaskFilter) -> tuple[List[Task], int]:
        """Получение списка заявок с фильтрацией"""
        try:
            # Строим фильтр MongoDB
            mongo_filter = {}
            
            if task_filter.status:
                mongo_filter["status"] = {"$in": [s.value for s in task_filter.status]}
            
            if task_filter.category:
                mongo_filter["category"] = {"$in": task_filter.category}
            
            if task_filter.priority:
                mongo_filter["priority"] = {"$in": [p.value for p in task_filter.priority]}
            
            if task_filter.created_by:
                mongo_filter["created_by"] = task_filter.created_by
            
            if task_filter.assigned_to:
                mongo_filter["assigned_to"] = task_filter.assigned_to
            
            if task_filter.location_id:
                mongo_filter["location_id"] = task_filter.location_id
            
            # Фильтр по времени создания
            if task_filter.created_from or task_filter.created_to:
                date_filter = {}
                if task_filter.created_from:
                    try:
                        date_filter["$gte"] = datetime.fromisoformat(task_filter.created_from.replace('Z', '+00:00'))
                    except ValueError as e:
                        logger.warning(f"Invalid date format in created_from: {task_filter.created_from}")
                        
                if task_filter.created_to:
                    try:
                        date_filter["$lte"] = datetime.fromisoformat(task_filter.created_to.replace('Z', '+00:00'))
                    except ValueError as e:
                        logger.warning(f"Invalid date format in created_to: {task_filter.created_to}")
                        
                if date_filter:
                    mongo_filter["created_at"] = date_filter
            
            # Текстовый поиск
            if task_filter.search_text:
                mongo_filter["$or"] = [
                    {"title": {"$regex": task_filter.search_text, "$options": "i"}},
                    {"description": {"$regex": task_filter.search_text, "$options": "i"}},
                    {"task_number": {"$regex": task_filter.search_text, "$options": "i"}}
                ]
            
            # Фильтр по тегам
            if task_filter.tags:
                mongo_filter["tags"] = {"$in": task_filter.tags}
            
            # Фильтр по рейтингу
            if task_filter.rating_min is not None or task_filter.rating_max is not None:
                rating_filter = {}
                if task_filter.rating_min is not None:
                    rating_filter["$gte"] = task_filter.rating_min
                if task_filter.rating_max is not None:
                    rating_filter["$lte"] = task_filter.rating_max
                mongo_filter["rating"] = rating_filter
            
            logger.info(f"MongoDB filter: {mongo_filter}")
            
            # Получаем общее количество
            total_count = await self.collection.count_documents(mongo_filter)
            
            # Строим запрос с пагинацией и сортировкой
            sort_direction = pymongo.ASCENDING if task_filter.sort_order == "asc" else pymongo.DESCENDING
            
            cursor = self.collection.find(mongo_filter).sort(
                task_filter.sort_by, sort_direction
            ).skip(task_filter.offset).limit(task_filter.limit)
            
            tasks = []
            async for task_doc in cursor:
                try:
                    task_doc["id"] = str(task_doc.pop("_id"))
                    tasks.append(Task(**task_doc))
                except Exception as e:
                    logger.error(f"Error parsing task document: {str(e)}", exc_info=True)
                    continue
            
            logger.info(f"Found {len(tasks)} tasks out of {total_count} total")
            return tasks, total_count
            
        except Exception as e:
            logger.error(f"Error in list_tasks: {str(e)}", exc_info=True)
            return [], 0

    async def change_status(self, task_id: str, new_status: TaskStatus, changed_by: str, comment: Optional[str] = None) -> Optional[Task]:
        """Изменение статуса заявки"""
        try:
            if not ObjectId.is_valid(task_id):
                logger.warning(f"Invalid ObjectId for status change: {task_id}")
                return None
            
            update_doc = {
                "status": new_status.value,
                "updated_at": datetime.now()
            }
            
            # Устанавливаем временные метки для переходов
            now = datetime.now()
            if new_status == TaskStatus.ASSIGNED:
                update_doc["assigned_at"] = now
            elif new_status == TaskStatus.IN_PROGRESS:
                update_doc["started_at"] = now
            elif new_status == TaskStatus.COMPLETED:
                update_doc["completed_at"] = now
            elif new_status == TaskStatus.CLOSED:
                update_doc["closed_at"] = now
            
            result = await self.collection.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count:
                logger.info(f"Status changed successfully for task {task_id}: {new_status.value}")
                return await self.get_task(task_id)
            else:
                logger.warning(f"No document was modified when changing status for task_id: {task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error in change_status for ID '{task_id}': {str(e)}", exc_info=True)
            return None

    async def assign_task(self, task_id: str, assigned_to: str, assigned_by: str, comment: Optional[str] = None) -> Optional[Task]:
        """Назначение исполнителя"""
        try:
            if not ObjectId.is_valid(task_id):
                logger.warning(f"Invalid ObjectId for task assignment: {task_id}")
                return None
            
            update_doc = {
                "assigned_to": assigned_to,
                "assigned_at": datetime.now(),
                "updated_at": datetime.now()
            }
            
            result = await self.collection.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count:
                logger.info(f"Task assigned successfully: {task_id} -> {assigned_to}")
                return await self.get_task(task_id)
            else:
                logger.warning(f"No document was modified when assigning task_id: {task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error in assign_task for ID '{task_id}': {str(e)}", exc_info=True)
            return None

    async def rate_task(self, task_id: str, rating: int, comment: Optional[str], rated_by: str) -> Optional[Task]:
        """Оценка выполненной заявки"""
        try:
            if not ObjectId.is_valid(task_id):
                logger.warning(f"Invalid ObjectId for task rating: {task_id}")
                return None
            
            update_doc = {
                "rating": rating,
                "rating_comment": comment,
                "rated_by": rated_by,
                "rated_at": datetime.now(),
                "updated_at": datetime.now()
            }
            
            result = await self.collection.update_one(
                {"_id": ObjectId(task_id)},
                {"$set": update_doc}
            )
            
            if result.modified_count:
                logger.info(f"Task rated successfully: {task_id} -> {rating} stars")
                return await self.get_task(task_id)
            else:
                logger.warning(f"No document was modified when rating task_id: {task_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error in rate_task for ID '{task_id}': {str(e)}", exc_info=True)
            return None

    async def get_task_statistics(self, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Получение статистики по заявкам"""
        try:
            pipeline = []
            
            # Применяем фильтры если они есть
            if filters:
                match_stage = {}
                if filters.get("date_from"):
                    try:
                        match_stage["created_at"] = {"$gte": datetime.fromisoformat(filters["date_from"].replace('Z', '+00:00'))}
                    except ValueError as e:
                        logger.warning(f"Invalid date format in date_from filter: {filters['date_from']}")
                        
                if filters.get("date_to"):
                    try:
                        if "created_at" not in match_stage:
                            match_stage["created_at"] = {}
                        match_stage["created_at"]["$lte"] = datetime.fromisoformat(filters["date_to"].replace('Z', '+00:00'))
                    except ValueError as e:
                        logger.warning(f"Invalid date format in date_to filter: {filters['date_to']}")
                
                if match_stage:
                    pipeline.append({"$match": match_stage})
            
            # Группировка для подсчета статистик
            pipeline.extend([
                {
                    "$group": {
                        "_id": None,
                        "total_tasks": {"$sum": 1},
                        "new_tasks": {"$sum": {"$cond": [{"$eq": ["$status", "new"]}, 1, 0]}},
                        "assigned_tasks": {"$sum": {"$cond": [{"$eq": ["$status", "assigned"]}, 1, 0]}},
                        "in_progress_tasks": {"$sum": {"$cond": [{"$eq": ["$status", "in_progress"]}, 1, 0]}},
                        "completed_tasks": {"$sum": {"$cond": [{"$eq": ["$status", "completed"]}, 1, 0]}},
                        "closed_tasks": {"$sum": {"$cond": [{"$eq": ["$status", "closed"]}, 1, 0]}},
                        "rejected_tasks": {"$sum": {"$cond": [{"$eq": ["$status", "rejected"]}, 1, 0]}},
                        "avg_rating": {"$avg": "$rating"},
                        "total_rated": {"$sum": {"$cond": [{"$ne": ["$rating", None]}, 1, 0]}}
                    }
                }
            ])
            
            result = await self.collection.aggregate(pipeline).to_list(1)
            
            if result:
                stats = result[0]
                stats.pop("_id", None)
                logger.info(f"Statistics calculated: {stats}")
                return stats
            else:
                # Возвращаем значения по умолчанию, если нет данных
                default_stats = {
                    "total_tasks": 0,
                    "new_tasks": 0,
                    "assigned_tasks": 0,
                    "in_progress_tasks": 0,
                    "completed_tasks": 0,
                    "closed_tasks": 0,
                    "rejected_tasks": 0,
                    "avg_rating": None,
                    "total_rated": 0
                }
                logger.info("No tasks found, returning default statistics")
                return default_stats
                
        except Exception as e:
            logger.error(f"Error in get_task_statistics: {str(e)}", exc_info=True)
            return {
                "total_tasks": 0,
                "new_tasks": 0,
                "assigned_tasks": 0,
                "in_progress_tasks": 0,
                "completed_tasks": 0,
                "closed_tasks": 0,
                "rejected_tasks": 0,
                "avg_rating": None,
                "total_rated": 0
            }