from pydantic import BaseModel,Field
from typing import Any
class PEventsRecordCreate(BaseModel):
 title:str=Field(min_length=2,max_length=180)
 description:str|None=None
 metadata:dict[str,Any]=Field(default_factory=dict)
