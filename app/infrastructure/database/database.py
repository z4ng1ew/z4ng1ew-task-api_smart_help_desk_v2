from app.core.database import db as core_db
from app.infrastructure.repositories.task_repository import MongoTaskRepository
from app.infrastructure.repositories.history_repository import MongoTaskHistoryRepository


class Database:
    def __init__(self):
        self.db = core_db

    def get_task_repository(self) -> TaskRepository:
        """Получение репозитория заявок"""
        return MongoTaskRepository(self.db.get_db())

    def get_history_repository(self) -> TaskHistoryRepository:
        """Получение репозитория истории"""
        return MongoTaskHistoryRepository(self.db.get_db())