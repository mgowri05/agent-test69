import time
from typing import Any, Dict, Optional, Union

from fastapi import Request, Response

from agents.utils.logger import logger
from agents.utils.context import get_request_context_for_logging


class LoggingHelper:
    @staticmethod
    def log_request_start(request: Request) -> float:
        """
        Log the start of a request and return the start time.

        Args:
            request: The FastAPI request object

        Returns:
            Start time as a float (for calculating duration)
        """
        start_time = time.time()

        extra = {
            "method": request.method,
            "path": request.url.path,
            "query_params": str(request.query_params),
            "client_host": request.client.host if request.client else "unknown",
            **get_request_context_for_logging(),
        }

        msg = f"Request started: {request.method} {request.url.path}"
        # If request path is either readyz or healthz change to debug level
        if request.url.path in ["/api/v1/readyz", "/api/v1/healthz"]:
            logger.debug(msg, extra=extra)
            return start_time

        else:
            logger.info(msg, extra=extra)
        return start_time

    @staticmethod
    def log_request_end(
        request: Request, response: Response, start_time: float
    ) -> float:
        """
        Log the completion of a request.

        Args:
            request: The FastAPI request object
            response: The FastAPI response object
            start_time: The start time returned from log_request_start

        Returns:
            Process time in milliseconds
        """
        process_time = time.time() - start_time
        process_time_ms = round(process_time * 1000, 2)

        extra = {
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "process_time_ms": process_time_ms,
            **get_request_context_for_logging(),
        }

        msg = (
            f"Request completed: {request.method} {request.url.path} - {response.status_code}",
        )

        # If request path is either readyz or healthz change to debug level
        if request.url.path in ["/api/v1/readyz", "/api/v1/healthz"]:
            logger.debug(msg, extra=extra)
            return process_time_ms

        else:
            logger.info(msg, extra=extra)
        return process_time_ms

    @staticmethod
    def log_request_error(
        request: Request,
        error: Union[str, Exception],
        start_time: Optional[float] = None,
    ):
        """
        Log an error that occurred during request processing.

        Args:
            request: The FastAPI request object
            error: The error string or exception
            start_time: Optional start time to calculate duration
        """
        extra = {
            "method": request.method,
            "path": request.url.path,
            "error": str(error),
            **get_request_context_for_logging(),
        }

        if start_time is not None:
            process_time = time.time() - start_time
            extra["process_time_ms"] = round(process_time * 1000, 2)

        logger.error(
            f"Request failed: {request.method} {request.url.path} - {str(error)}",
            extra=extra,
            exc_info=isinstance(error, Exception),
        )

    @staticmethod
    def log_operation(
        operation_name: str,
        level: str = "info",
        msg: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
        exc_info: Optional[Union[bool, Exception]] = None,
    ):
        """
        Log an operation with standardized formatting.

        Args:
            operation_name: Name of the operation
            level: Log level (debug, info, warning, error, critical)
            msg: Optional message to include
            extra: Additional data to include in the log
            exc_info: Exception info to include
        """
        log_message = msg or f"Operation: {operation_name}"

        log_extra = {
            "operation": operation_name,
            **get_request_context_for_logging(),
        }

        if extra:
            log_extra.update(extra)

        log_method = getattr(logger, level.lower(), logger.info)
        log_method(log_message, extra=log_extra, exc_info=exc_info)
