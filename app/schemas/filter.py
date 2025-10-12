from pydantic import BaseModel

class FilterBase(BaseModel):
    name: str
    description: str | None = None

class FilterCreate(FilterBase):
    pass

class Filter(FilterBase):
    id: int

    class Config:
        orm_mode = True
