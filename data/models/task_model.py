
from bson.objectid import ObjectId
from pydantic import BaseModel, Field, BeforeValidator, ConfigDict
from typing import List, Optional
from typing_extensions import Annotated

PyObjectId = Annotated[str, BeforeValidator(str)]

class Task(BaseModel):
    id: PyObjectId = Field(alias="_id", default=None)
    task_name: str = ''
    task_type: str = ''
    risk_level: int = 1
    complexity_level: int = 1
    priority_level: int = 1
    actual_hours: int = 2

    class Config:
        populate_by_name = True
        json_encoders = {ObjectId: str}
        validate_by_name = True
        extra = 'allow'

class TaskList(BaseModel):
    data:list[Task]