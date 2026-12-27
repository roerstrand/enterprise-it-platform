from pydantic import BaseModel

class CIEditSchema(BaseModel):
    name: str
    ci_type: str
    environment: str