from pydantic import BaseModel

class CICreateSchema(BaseModel):
    name: str
    ci_type: str
    environment: str
