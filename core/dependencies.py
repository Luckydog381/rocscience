"""
Dependency injection container for the Rocscience AI Agent
"""
from typing import Dict, Type, TypeVar, Callable, Any
from functools import lru_cache
import logging

from rag.retriever import HybridRetriever
from tools.settlement import SettlementCalculator
from tools.bearing_capacity import TerzaghiBearingCapacityCalculator
from config.settings import settings

logger = logging.getLogger(__name__)

T = TypeVar('T')


class Container:
    """Simple dependency injection container"""
    
    def __init__(self):
        self._services: Dict[Type, Any] = {}
        self._factories: Dict[Type, Callable] = {}
        self._singletons: Dict[Type, Any] = {}
    
    def register_singleton(self, service_type: Type[T], instance: T) -> None:
        """Register a singleton instance"""
        self._singletons[service_type] = instance
        logger.debug(f"Registered singleton: {service_type.__name__}")
    
    def register_factory(self, service_type: Type[T], factory: Callable[[], T]) -> None:
        """Register a factory function"""
        self._factories[service_type] = factory
        logger.debug(f"Registered factory: {service_type.__name__}")
    
    def get(self, service_type: Type[T]) -> T:
        """Get a service instance"""
        # Check singletons first
        if service_type in self._singletons:
            return self._singletons[service_type]
        
        # Check factories
        if service_type in self._factories:
            instance = self._factories[service_type]()
            # Cache as singleton after creation
            self._singletons[service_type] = instance
            return instance
        
        # Try to create automatically
        try:
            instance = service_type()
            self._singletons[service_type] = instance
            return instance
        except Exception as e:
            logger.error(f"Failed to create instance of {service_type.__name__}: {e}")
            raise


# Global container instance
container = Container()


@lru_cache(maxsize=1)
def get_container() -> Container:
    """Get the global container instance"""
    return container


def setup_dependencies():
    """Setup all application dependencies"""
    logger.info("Setting up dependencies...")
    
    # Register factories for services that need special initialization
    container.register_factory(
        HybridRetriever,
        lambda: HybridRetriever()
    )
    
    container.register_factory(
        SettlementCalculator,
        lambda: SettlementCalculator()
    )
    
    container.register_factory(
        TerzaghiBearingCapacityCalculator,
        lambda: TerzaghiBearingCapacityCalculator()
    )
    
    logger.info("Dependencies setup completed")


def get_service(service_type: Type[T]) -> T:
    """Convenience function to get a service"""
    return get_container().get(service_type)


# Dependency injection decorators for FastAPI
def Depends(service_type: Type[T]) -> T:
    """FastAPI dependency injection"""
    def dependency():
        return get_service(service_type)
    return dependency
