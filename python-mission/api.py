
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Optional
import uvicorn
import uuid
from datetime import datetime

app = FastAPI(title="Mission Pizza API", version="1.0.0")

# Mock Database
MENU = [
    {"id": "piz_margherita", "name": "Margherita", "price": 12.99, "description": "Classic tomato and mozzarella"},
    {"id": "piz_pepperoni", "name": "Pepperoni", "price": 14.99, "description": "Spicy pepperoni slices"},
    {"id": "piz_veggie", "name": "Veggie Supreme", "price": 13.99, "description": "Loaded with vegetables"}
]
ORDERS: Dict[str, Dict] = {}

class OrderItem(BaseModel):
    items: List[str]
    customer_name: Optional[str] = "Guest"

@app.get("/menu", operation_id="list_menu")
def list_menu():
    """Returns a list of all pizzas on the menu."""
    return MENU

@app.post("/orders", operation_id="place_order", status_code=201)
def place_order(order: OrderItem):
    """Place a new order."""
    if not order.items:
        raise HTTPException(status_code=400, detail="No items specified")
    
    # In a real app, validate item IDs here
    
    order_id = f"ord_{uuid.uuid4().hex[:6]}"
    new_order = {
        "order_id": order_id,
        "customer_name": order.customer_name,
        "items": order.items,
        "status": "confirmed",
        "estimated_time": 20, # minutes
        "created_at": datetime.now().isoformat()
    }
    ORDERS[order_id] = new_order
    return {
        "order_id": order_id,
        "status": "confirmed",
        "estimated_time": 20
    }

@app.get("/orders/{order_id}", operation_id="get_order_status")
def get_order_status(order_id: str):
    """Get order status."""
    order = ORDERS.get(order_id)
    if not order:
        raise HTTPException(status_code=404, detail=f"Order {order_id} not found")
    
    return {
        "order_id": order_id,
        "status": order["status"],
        "eta": f"{order['estimated_time']} minutes"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
