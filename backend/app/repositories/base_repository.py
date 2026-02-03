"""
Base repository implementation for common CRUD operations.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar
from uuid import UUID

from sqlalchemy.orm import Session

from ..core import get_logger

logger = get_logger("repositories.base")

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")


class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType], ABC):
    """
    Base repository class with common CRUD operations.
    
    Provides standard database operations while maintaining strict separation
    between data access and business logic.
    """
    
    def __init__(self, model: Type[ModelType], db: Session):
        """
        Initialize repository.
        
        Args:
            model: SQLAlchemy model class
            db: Database session
        """
        self.model = model
        self.db = db
    
    def get_by_id(self, id: Any) -> Optional[ModelType]:
        """
        Get entity by ID.
        
        Args:
            id: Entity ID
            
        Returns:
            Entity if found, None otherwise
        """
        try:
            return self.db.query(self.model).filter(self.model.id == id).first()
        except Exception as e:
            logger.error(f"Failed to get {self.model.__name__} by ID {id}: {e}")
            raise
    
    def get_by_uuid(self, uuid: UUID) -> Optional[ModelType]:
        """
        Get entity by UUID.
        
        Args:
            uuid: Entity UUID
            
        Returns:
            Entity if found, None otherwise
        """
        try:
            # Assume UUID field is named with pattern {model}_id
            uuid_field = getattr(self.model, f"{self.model.__tablename__}_id", None)
            if uuid_field is None:
                raise AttributeError(f"Model {self.model.__name__} has no UUID field")
            
            return self.db.query(self.model).filter(uuid_field == uuid).first()
        except Exception as e:
            logger.error(f"Failed to get {self.model.__name__} by UUID {uuid}: {e}")
            raise
    
    def get_all(
        self, 
        skip: int = 0, 
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ModelType]:
        """
        Get all entities with optional filtering and pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            filters: Optional filters to apply
            
        Returns:
            List of entities
        """
        try:
            query = self.db.query(self.model)
            
            # Apply filters if provided
            if filters:
                for field, value in filters.items():
                    if hasattr(self.model, field):
                        query = query.filter(getattr(self.model, field) == value)
            
            return query.offset(skip).limit(limit).all()
        except Exception as e:
            logger.error(f"Failed to get {self.model.__name__} list: {e}")
            raise
    
    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """
        Count entities with optional filtering.
        
        Args:
            filters: Optional filters to apply
            
        Returns:
            Count of entities
        """
        try:
            query = self.db.query(self.model)
            
            # Apply filters if provided
            if filters:
                for field, value in filters.items():
                    if hasattr(self.model, field):
                        query = query.filter(getattr(self.model, field) == value)
            
            return query.count()
        except Exception as e:
            logger.error(f"Failed to count {self.model.__name__}: {e}")
            raise
    
    def create(self, obj_in: CreateSchemaType) -> ModelType:
        """
        Create new entity.
        
        Args:
            obj_in: Creation schema
            
        Returns:
            Created entity
        """
        try:
            # Convert schema to dict if it's a Pydantic model
            if hasattr(obj_in, 'dict'):
                obj_data = obj_in.dict()
            else:
                obj_data = obj_in
            
            db_obj = self.model(**obj_data)
            self.db.add(db_obj)
            self.db.commit()
            self.db.refresh(db_obj)
            
            logger.info(f"Created {self.model.__name__}: {db_obj}")
            return db_obj
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create {self.model.__name__}: {e}")
            raise
    
    def update(self, db_obj: ModelType, obj_in: UpdateSchemaType) -> ModelType:
        """
        Update existing entity.
        
        Args:
            db_obj: Existing entity
            obj_in: Update schema
            
        Returns:
            Updated entity
        """
        try:
            # Convert schema to dict if it's a Pydantic model
            if hasattr(obj_in, 'dict'):
                update_data = obj_in.dict(exclude_unset=True)
            else:
                update_data = obj_in
            
            for field, value in update_data.items():
                if hasattr(db_obj, field):
                    setattr(db_obj, field, value)
            
            self.db.commit()
            self.db.refresh(db_obj)
            
            logger.info(f"Updated {self.model.__name__}: {db_obj}")
            return db_obj
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update {self.model.__name__}: {e}")
            raise
    
    def delete(self, db_obj: ModelType) -> bool:
        """
        Delete entity.
        
        Args:
            db_obj: Entity to delete
            
        Returns:
            True if deleted successfully
        """
        try:
            self.db.delete(db_obj)
            self.db.commit()
            
            logger.info(f"Deleted {self.model.__name__}: {db_obj}")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete {self.model.__name__}: {e}")
            raise