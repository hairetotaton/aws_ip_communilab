"""Decorators for common functionality"""
import functools
import logging
import time
from typing import Callable, Any, Optional, TypeVar, cast
from fastapi import HTTPException
from ..common.exceptions import BaseApplicationException

logger = logging.getLogger(__name__)

F = TypeVar('F', bound=Callable[..., Any])


def error_handler(default_return: Optional[Any] = None, log_errors: bool = True) -> Callable[[F], F]:
    """Decorator to handle exceptions in functions
    
    Args:
        default_return: Default value to return on error
        log_errors: Whether to log errors
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except BaseApplicationException as e:
                if log_errors:
                    logger.error(f"Application error in {func.__name__}: {e.message}")
                raise e.to_http_exception()
            except HTTPException:
                raise
            except Exception as e:
                if log_errors:
                    logger.error(f"Unexpected error in {func.__name__}: {str(e)}", exc_info=True)
                if default_return is not None:
                    return default_return
                raise HTTPException(status_code=500, detail="Internal server error")
        return cast(F, wrapper)
    return decorator


def async_error_handler(default_return: Optional[Any] = None, log_errors: bool = True) -> Callable[[F], F]:
    """Async version of error_handler decorator"""
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except BaseApplicationException as e:
                if log_errors:
                    logger.error(f"Application error in {func.__name__}: {e.message}")
                raise e.to_http_exception()
            except HTTPException:
                raise
            except Exception as e:
                if log_errors:
                    logger.error(f"Unexpected error in {func.__name__}: {str(e)}", exc_info=True)
                if default_return is not None:
                    return default_return
                raise HTTPException(status_code=500, detail="Internal server error")
        return cast(F, wrapper)
    return decorator


def time_it(name: Optional[str] = None) -> Callable[[F], F]:
    """Decorator to measure function execution time
    
    Args:
        name: Custom name for the timing log
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                elapsed_time = time.time() - start_time
                log_name = name or func.__name__
                logger.info(f"{log_name} took {elapsed_time:.3f} seconds")
        return cast(F, wrapper)
    return decorator


def async_time_it(name: Optional[str] = None) -> Callable[[F], F]:
    """Async version of time_it decorator"""
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                elapsed_time = time.time() - start_time
                log_name = name or func.__name__
                logger.info(f"{log_name} took {elapsed_time:.3f} seconds")
        return cast(F, wrapper)
    return decorator


def retry(max_attempts: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)) -> Callable[[F], F]:
    """Decorator to retry function on failure
    
    Args:
        max_attempts: Maximum number of attempts
        delay: Delay between attempts in seconds
        exceptions: Tuple of exceptions to catch and retry
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        logger.warning(
                            f"Attempt {attempt + 1}/{max_attempts} failed for {func.__name__}: {str(e)}"
                        )
                        time.sleep(delay)
                    else:
                        logger.error(
                            f"All {max_attempts} attempts failed for {func.__name__}: {str(e)}"
                        )
            raise last_exception
        return cast(F, wrapper)
    return decorator


def async_retry(max_attempts: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)) -> Callable[[F], F]:
    """Async version of retry decorator"""
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_attempts):
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        logger.warning(
                            f"Attempt {attempt + 1}/{max_attempts} failed for {func.__name__}: {str(e)}"
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            f"All {max_attempts} attempts failed for {func.__name__}: {str(e)}"
                        )
            raise last_exception
        return cast(F, wrapper)
    return decorator


def validate_session(session_required: bool = True) -> Callable[[F], F]:
    """Decorator to validate session in endpoints
    
    Args:
        session_required: Whether session is required
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Extract session_id from kwargs or args
            session_id = kwargs.get('session_id')
            if not session_id and len(args) > 1:
                # Try to get from request object
                request = args[1] if hasattr(args[1], 'session_id') else None
                if request:
                    session_id = getattr(request, 'session_id', None)
            
            if session_required and not session_id:
                raise HTTPException(status_code=400, detail="Session ID is required")
            
            return await func(*args, **kwargs)
        return cast(F, wrapper)
    return decorator


# Import asyncio only when needed
import asyncio