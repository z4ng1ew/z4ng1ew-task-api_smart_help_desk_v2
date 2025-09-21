"""Конфигурация индексов для MongoDB коллекций"""

from typing import List, Dict, Any
import logging

# Используем стандартное логирование - оно уже настроено в core
logger = logging.getLogger(__name__)

# Конфигурация индексов для всех коллекций
DATABASE_INDEXES = {
    "tasks": {
        "single": [
            {"keys": [("status", 1)], "name": "status_idx"},
            {"keys": [("created_by", 1)], "name": "created_by_idx"},
            {"keys": [("assigned_to", 1)], "name": "assigned_to_idx"},
            {"keys": [("category", 1)], "name": "category_idx"},
            {"keys": [("priority", 1)], "name": "priority_idx"},
            {"keys": [("location_id", 1)], "name": "location_id_idx"},
            {"keys": [("created_at", -1)], "name": "created_at_idx"},
            {"keys": [("updated_at", -1)], "name": "updated_at_idx"},
        ],
        "unique": [
            {"keys": [("task_number", 1)], "name": "task_number_unique_idx", "unique": True}
        ],
        "composite": [
            {"keys": [("status", 1), ("created_at", -1)], "name": "status_created_composite_idx"},
            {"keys": [("created_by", 1), ("status", 1)], "name": "created_status_composite_idx"},
            {"keys": [("assigned_to", 1), ("status", 1)], "name": "assigned_status_composite_idx"},
        ],
        "text": [
            {"keys": [("title", "text"), ("description", "text"), ("task_number", "text")], 
             "name": "text_search_idx"}
        ]
    },
    "task_history": {
        "single": [
            {"keys": [("task_id", 1)], "name": "task_id_idx"},
            {"keys": [("changed_by", 1)], "name": "changed_by_idx"},
            {"keys": [("changed_at", -1)], "name": "changed_at_idx"},
        ],
        "composite": [
            {"keys": [("task_id", 1), ("changed_at", -1)], "name": "task_changed_composite_idx"},
        ]
    },
    "counters": {
        "single": [
            {"keys": [("_id", 1)], "name": "counter_id_idx"},
        ]
    }
}

class IndexBuilder:
    """Построитель индексов для коллекций MongoDB"""
    
    @staticmethod
    async def create_indexes_for_collection(collection, collection_name: str, index_configs: List[Dict[str, Any]]):
        """Создание индексов для конкретной коллекции"""
        created_indexes = []
        
        for config in index_configs:
            try:
                keys = config["keys"]
                index_name = config.get("name", None)
                options = {k: v for k, v in config.items() if k not in ["keys", "name"]}
                
                if index_name:
                    options["name"] = index_name
                
                result = await collection.create_index(keys, **options)
                created_indexes.append(result)
                # Минимальное логирование - достаточно INFO уровня
                logger.debug(f"Created index '{result}' for collection '{collection_name}'")
                
            except Exception as e:
                logger.error(f"Failed to create index for collection '{collection_name}': {e}")
                raise
        
        return created_indexes
    
    @staticmethod
    async def create_all_indexes(db):
        """Создание всех индексов для базы данных"""
        total_indexes = 0
        
        try:
            for collection_name, index_types in DATABASE_INDEXES.items():
                collection = db[collection_name]
                
                for index_type, indexes in index_types.items():
                    if indexes:
                        created = await IndexBuilder.create_indexes_for_collection(
                            collection, collection_name, indexes
                        )
                        total_indexes += len(created)
            
            logger.info(f"✅ Successfully created {total_indexes} indexes across all collections")
            
        except Exception as e:
            logger.error(f"❌ Error creating indexes: {e}")
            raise
    
    @staticmethod
    async def get_collection_indexes(collection) -> List[Dict[str, Any]]:
        """Получение списка существующих индексов для коллекции"""
        try:
            indexes = []
            async for index in collection.list_indexes():
                indexes.append(index)
            return indexes
        except Exception as e:
            logger.error(f"Error getting collection indexes: {e}")
            raise
    
    @staticmethod
    async def verify_indexes(collection, expected_indexes: List[Dict[str, Any]]) -> bool:
        """Проверка наличия ожидаемых индексов"""
        try:
            existing_indexes = await IndexBuilder.get_collection_indexes(collection)
            existing_names = {idx.get('name') for idx in existing_indexes}
            
            expected_names = {idx.get('name') for idx in expected_indexes if idx.get('name')}
            
            missing_indexes = expected_names - existing_names
            if missing_indexes:
                logger.warning(f"Missing indexes: {missing_indexes}")
                return False
            
            logger.info("✅ All expected indexes are present")
            return True
            
        except Exception as e:
            logger.error(f"Error verifying indexes: {e}")
            return False