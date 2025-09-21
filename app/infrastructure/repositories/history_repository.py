"""Репозиторий для работы с историей заявок"""

from motor.motor_asyncio import AsyncIOMotorDatabase
from app.domain.repositories import TaskHistoryRepository
from app.domain.models import TaskHistory
from typing import List, Optional, Tuple
from bson import ObjectId
from datetime import datetime
import pymongo
import logging

logger = logging.getLogger(__name__)

class MongoTaskHistoryRepository(TaskHistoryRepository):
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db.task_history

    async def create_history_record(self, history: TaskHistory) -> TaskHistory:
        """Создание записи в истории"""
        try:
            history_dict = history.dict(exclude={"id"})
            result = await self.collection.insert_one(history_dict)
            history.id = str(result.inserted_id)
            logger.info(f"History record created: {history.action} for task {history.task_id}")
            return history
        except Exception as e:
            logger.error(f"Error in create_history_record: {str(e)}", exc_info=True)
            return history

    async def get_task_history(self, task_id: str, limit: int = 50, offset: int = 0) -> tuple[List[TaskHistory], int]:
        """Получение истории изменений заявки"""
        try:
            filter_doc = {"task_id": task_id}
            total_count = await self.collection.count_documents(filter_doc)
            cursor = self.collection.find(filter_doc).sort(
                "changed_at", pymongo.DESCENDING
            ).skip(offset).limit(limit)
            
            history_records = []
            async for record in cursor:
                try:
                    record["id"] = str(record.pop("_id"))
                    history_records.append(TaskHistory(**record))
                except Exception as e:
                    logger.error(f"Error parsing history record: {str(e)}", exc_info=True)
                    continue
                    
            logger.info(f"Retrieved {len(history_records)} history records for task {task_id}")
            return history_records, total_count
        except Exception as e:
            logger.error(f"Error in get_task_history for task {task_id}: {str(e)}", exc_info=True)
            return [], 0

    async def get_user_history(self, user_id: str, limit: int = 50, offset: int = 0) -> tuple[List[TaskHistory], int]:
        """Получение истории действий пользователя"""
        try:
            filter_doc = {"changed_by": user_id}
            total_count = await self.collection.count_documents(filter_doc)
            cursor = self.collection.find(filter_doc).sort(
                "changed_at", pymongo.DESCENDING
            ).skip(offset).limit(limit)
            
            history_records = []
            async for record in cursor:
                try:
                    record["id"] = str(record.pop("_id"))
                    history_records.append(TaskHistory(**record))
                except Exception as e:
                    logger.error(f"Error parsing history record: {str(e)}", exc_info=True)
                    continue
                    
            logger.info(f"Retrieved {len(history_records)} history records for user {user_id}")
            return history_records, total_count
        except Exception as e:
            logger.error(f"Error in get_user_history for user {user_id}: {str(e)}", exc_info=True)
            return [], 0