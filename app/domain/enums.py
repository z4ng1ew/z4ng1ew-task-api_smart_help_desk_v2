from enum import Enum

class TaskStatus(str, Enum):
    NEW = "new"
    ASSIGNED = "assigned" 
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CLOSED = "closed"
    REJECTED = "rejected"

class TaskPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium" 
    HIGH = "high"
    CRITICAL = "critical"

class TaskCategory(str, Enum):
    ELECTRICAL = "electrical"
    PLUMBING = "plumbing"
    REPAIR = "repair"
    STATIONERY = "stationery"
    CLEANING = "cleaning"
    OTHER = "other"