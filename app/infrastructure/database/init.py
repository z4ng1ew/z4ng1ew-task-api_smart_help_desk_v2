"""Инициализация базы данных и создание индексов"""

from app.core.database import db as core_db
from .indexes import IndexBuilder
import logging

logger = logging.getLogger(__name__)

async def init_database():
    """Инициализация подключения к базе данных"""
    try:
        await core_db.connect()
        await core_db.client.admin.command('ping')
        logger.info("✅ Successfully connected to MongoDB")
        await create_indexes()
        logger.info("✅ Database indexes created")
    except Exception as e:
        logger.error(f"❌ Error connecting to MongoDB: {e}")
        raise

async def shutdown_database():
    """Закрытие подключения к базе данных"""
    try:
        await core_db.disconnect()
        logger.info("📤 MongoDB connection closed")
    except Exception as e:
        logger.error(f"❌ Error closing MongoDB connection: {e}")
        raise

async def create_indexes():
    """Создание индексов для всех коллекций"""
    try:
        db = core_db.get_db()
        await IndexBuilder.create_all_indexes(db)
        logger.info("✅ All database indexes created successfully")
    except Exception as e:
        logger.error(f"❌ Error creating database indexes: {e}")
        raise

async def drop_indexes():
    """Удаление всех индексов (для разработки и тестирования)"""
    try:
        db = core_db.get_db()
        
        # Удаление индексов для tasks
        await db.tasks.drop_indexes()
        logger.info("🧹 Dropped indexes for tasks collection")
        
        # Удаление индексов для task_history
        await db.task_history.drop_indexes()
        logger.info("🧹 Dropped indexes for task_history collection")
        
        # Удаление индексов для counters
        await db.counters.drop_indexes()
        logger.info("🧹 Dropped indexes for counters collection")
        
    except Exception as e:
        logger.error(f"❌ Error dropping database indexes: {e}")
        raise

async def recreate_indexes():
    """Пересоздание всех индексов"""
    try:
        await drop_indexes()
        await create_indexes()
        logger.info("🔄 Indexes recreated successfully")
    except Exception as e:
        logger.error(f"❌ Error recreating indexes: {e}")
        raise