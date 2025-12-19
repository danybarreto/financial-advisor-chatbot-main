from pydantic import BaseModel

class AskIn(BaseModel):
    content: str
