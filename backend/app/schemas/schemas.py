from pydantic import BaseModel

class JobCreate(BaseModel):
    filename: str