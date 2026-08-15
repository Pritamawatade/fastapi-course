from pydantic import BaseModel

class Item(BaseModel):
    id: int
    name: str
    description: str
    price: float
    category: str
    available: bool
    
class MenuResponse(BaseModel):
    status: str = "success"
    count: int
    menu: list[Item]