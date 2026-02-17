from typing import Generic, Optional, TypeVar
from pydantic import BaseModel, Field
from enum import Enum

T = TypeVar("T")

class APIResponse(BaseModel, Generic[T]): 
    """Standard API response model."""

    status: int = Field(..., description="Whether the request was successful")
    message: str = Field(
        ..., description="What is in the response / what action was performed / error"
    )
    data: Optional[T] = Field(None, description="Response data when successful")

class SKUStreamEventType(str, Enum):
    ERROR = "error"
    GENERATE = "generate"
    PDF = "pdf"
    EXCEL = "excel"
    COMPLETED = "completed"

