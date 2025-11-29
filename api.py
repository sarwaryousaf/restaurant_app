from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
import json
import random
import os
import pandas as pd
from datetime import datetime

app = FastAPI()

# Add CORS middleware to allow requests from different origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Serve static files directly (Vercel serverless compatible)
@app.get("/static/charts.js")
def get_charts_js():
    file_path = os.path.join(os.path.dirname(__file__), "charts.js")
    return FileResponse(file_path, media_type="application/javascript")

@app.get("/dashboard", response_class=HTMLResponse)
def read_dashboard():
    file_path = os.path.join(os.path.dirname(__file__), "dashboard.html")
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


# Load menu from existing file
try:
    with open('menu.json', 'r') as f:
        MENU = json.load(f)
except FileNotFoundError:
    MENU = {}

# In-memory storage for orders
orders_db = []

# Pydantic models
class OrderItem(BaseModel):
    item_id: str
    qty: int

class OrderCreate(BaseModel):
    items: List[OrderItem]
    user_detail: str

class Order(BaseModel):
    order_id: int
    items: List[dict]
    total_amount: float
    status: str
    user_detail: str

class StatusUpdate(BaseModel):
    status: str

@app.get("/menu")
def get_menu():
    return MENU

@app.get("/orders", response_model=List[Order])
def get_all_orders():
    return orders_db

@app.get("/orders/{order_id}", response_model=Order)
def get_order(order_id: int):
    for order in orders_db:
        if order["order_id"] == order_id:
            return order
    raise HTTPException(status_code=404, detail="Order not found")

@app.post("/orders", response_model=Order)
def create_order(order_data: OrderCreate):
    order_items = []
    total_amount = 0.0
    
    for item in order_data.items:
        if item.item_id in MENU:
            menu_item = MENU[item.item_id]
            order_items.append({
                "item_id": item.item_id,
                "name": menu_item["name"],
                "price": menu_item["price"],
                "qty": item.qty
            })
            total_amount += menu_item["price"] * item.qty
        else:
            pass

    new_order = {
        "order_id": random.randint(1000, 9999),
        "items": order_items,
        "total_amount": total_amount,
        "status": "Pending",
        "user_detail": order_data.user_detail
    }
    
    orders_db.append(new_order)
    return new_order

@app.post("/orders/{order_id}/cancel")
def cancel_order(order_id: int):
    for order in orders_db:
        if order["order_id"] == order_id:
            order["status"] = "Cancelled"
            return {"message": "Order cancelled successfully", "order_id": order_id}
    raise HTTPException(status_code=404, detail="Order not found")

@app.put("/orders/{order_id}/status")
def update_order_status(order_id: int, data: StatusUpdate):
    for order in orders_db:
        if order["order_id"] == order_id:
            # Normalize status to Title Case
            new_status = data.status.capitalize()
            order["status"] = new_status
            return {"message": "Order status updated", "order_id": order_id, "new_status": new_status}
    raise HTTPException(status_code=404, detail="Order not found")

# Excel Export Endpoints
@app.get("/export/orders")
def export_orders_excel():
    if not orders_db:
        raise HTTPException(status_code=404, detail="No orders to export")
    
    # Flatten orders for Excel
    rows = []
    for order in orders_db:
        items_str = ", ".join([f"{item.get('name', item.get('item_id'))} x{item.get('qty', 1)}" for item in order['items']])
        rows.append({
            "Order ID": order['order_id'],
            "Items": items_str,
            "Total Amount": order['total_amount'],
            "Status": order['status'],
            "Customer": order['user_detail']
        })
    
    df = pd.DataFrame(rows)
    filename = f"orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(filename, index=False)
    
    return FileResponse(filename, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', filename=filename)

@app.get("/export/menu")
def export_menu_excel():
    if not MENU:
        raise HTTPException(status_code=404, detail="No menu items to export")
    
    rows = []
    for key, item in MENU.items():
        rows.append({
            "Item ID": key,
            "Name": item['name'],
            "Price": item['price'],
            "Description": item.get('description', '')
        })
    
    df = pd.DataFrame(rows)
    filename = f"menu_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    df.to_excel(filename, index=False)
    
    return FileResponse(filename, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', filename=filename)

# Chatbot Logic & Session Management
class ChatRequest(BaseModel):
    message: str
    user_id: str

user_carts = {}

def get_intent(user_input):
    user_input = user_input.lower()
    if any(word in user_input for word in ["hi", "hello", "hey", "start"]):
        return "greet"
    elif any(word in user_input for word in ["menu", "food", "list"]):
        return "show_menu"
    elif "details" in user_input or "about" in user_input:
        return "show_item_details"
    elif any(word in user_input for word in ["category", "categories"]):
        return "show_categories"
    elif any(word in user_input for word in ["human", "agent"]):
        return "talk_to_human"
    elif any(word in user_input for word in ["order", "have", "want", "get"]) and not "status" in user_input and not "track" in user_input and not "confirm" in user_input and not "cancel" in user_input:
        return "take_order"
    elif "confirm" in user_input or "yes" in user_input:
        return "confirm_order"
    elif "cancel" in user_input:
        return "cancel_order"
    elif "track" in user_input or "status" in user_input or "where" in user_input:
        return "track_order"
    elif "hours" in user_input or "location" in user_input or "vegan" in user_input:
        return "answer_faq"
    else:
        return "fallback"

@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    user_input = request.message
    user_id = request.user_id
    intent = get_intent(user_input)
    
    if user_id not in user_carts:
        user_carts[user_id] = []
    
    cart = user_carts[user_id]
    response = ""
    
    if intent == "greet":
        response = "Welcome to The Tasty Byte! I can show you the menu, take your order, or answer questions."
    elif intent == "show_menu":
        response = "Here is our menu:\\n"
        for key, item in MENU.items():
            response += f"- {item['name']} (${item['price']})\\n"
    elif intent == "show_categories":
        response = "We have Burgers, Pizzas, Salads, and Drinks."
    elif intent == "show_item_details":
        found = False
        for key, item in MENU.items():
            if key in user_input.lower() or item['name'].lower() in user_input.lower():
                response = f"{item['name']}: {item['description']} - ${item['price']}"
                found = True
                break
        if not found:
            response = "Which item would you like to know about?"
    elif intent == "take_order":
        found = False
        for key, item in MENU.items():
            if key in user_input.lower() or item['name'].lower() in user_input.lower():
                cart.append(item)
                response = f"Added {item['name']} to your cart. Anything else?"
                found = True
                break
        if not found:
            response = "I didn't catch which item you wanted."
    elif intent == "confirm_order":
        if not cart:
            response = "Your cart is empty."
        else:
            total = sum(item['price'] for item in cart)
            order_id = random.randint(1000, 9999)
            
            new_order = {
                "order_id": order_id,
                "items": cart[:],
                "total_amount": total,
                "status": "Pending",
                "user_detail": f"Web User {user_id}"
            }
            orders_db.append(new_order)
            user_carts[user_id] = []
            response = f"Order confirmed! Order ID: #{order_id}. Total: ${total}. Ready in 15 mins."
    elif intent == "cancel_order":
        if cart:
            user_carts[user_id] = []
            response = "I've cleared your current cart."
        else:
            response = "You don't have an active cart to cancel."
    elif intent == "track_order":
        import re
        match = re.search(r'#?(\d{4})', user_input)
        if match:
            oid = int(match.group(1))
            found_order = next((o for o in orders_db if o["order_id"] == oid), None)
            if found_order:
                response = f"Order #{oid} is currently: {found_order['status']}"
            else:
                response = f"Order #{oid} not found."
        else:
            response = "Please provide your Order ID (e.g., #1234)."
    elif intent == "talk_to_human":
        response = "Connecting you to an agent..."
    elif intent == "answer_faq":
        response = "We are open 11 AM - 10 PM at 123 Digital Ave."
    else:
        response = "I'm not sure I understand. Try asking for the menu."
        
    return {"response": response}

@app.get("/", response_class=HTMLResponse)
def read_root():
    file_path = os.path.join(os.path.dirname(__file__), "customer_ui.html")
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/api/dashboard-stats")
def get_dashboard_stats():
    status_counts = {"Pending": 0, "Preparing": 0, "Delivered": 0, "Cancelled": 0}
    for order in orders_db:
        status = order.get("status", "Pending")
        # Normalize status for counting
        status = status.capitalize()
        
        if status in status_counts:
            status_counts[status] += 1
        else:
            # If we encounter a status not in our standard list, add it
            status_counts[status] = 1
            
    return {
      "orderStatus": status_counts,
      "dailyOrders": { "labels": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"], "data": [12, 19, 3, 5, 2, 3, len(orders_db)] }
    }
