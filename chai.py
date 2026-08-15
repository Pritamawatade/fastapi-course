from fastapi import FastAPI, Query, HTTPException
from models import MenuResponse
from data import menu
app = FastAPI(
    title="Chai point API",
    description="Read only menu API"
)

@app.get("/")
def root():
    return {
        "message": "Server is running..."
    }
    

@app.get("/menu", response_model=MenuResponse)
def get_menu(category: str | None = Query(None, description="Filter menu by category")):
    """Get menu items"""
    if category:
        filtered = [item for item in menu if item["category"].lower() == category.lower()]
        if not filtered:
            raise HTTPException(status_code=404, detail="No items found for the given category")
        return MenuResponse(count=len(filtered), menu=filtered) 
    
    return MenuResponse(count=len(menu), menu=menu)

@app.get("/menu/{item_id}", response_model=MenuResponse)
def get_by_id(item_id: int | None):
    item  = [item for item in menu if item["id"] == item_id]
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return MenuResponse(count=1, menu=[item[0]], status="success")