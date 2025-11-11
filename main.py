import os
from datetime import datetime, date
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from database import db, create_document, get_documents
from schemas import Customer, CheeseProduct, Order, OrderItem

app = FastAPI(title="Cheese Factory CRM API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "Cheese Factory CRM Backend"}


# Utility: compute order total given items
class OrderTotalResponse(BaseModel):
    subtotal: float
    item_count: int


@app.post("/api/order-total", response_model=OrderTotalResponse)
def compute_order_total(items: List[OrderItem]):
    subtotal = 0.0
    for it in items:
        price = it.unit_price if it.unit_price is not None else 0.0
        subtotal += price * float(it.quantity_kg)
    return {"subtotal": round(subtotal, 2), "item_count": len(items)}


# Database-backed endpoints
@app.post("/api/customers")
def create_customer(customer: Customer):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not available")
    inserted_id = create_document("customer", customer)
    return {"_id": inserted_id}


@app.get("/api/customers")
def list_customers(q: Optional[str] = None, limit: int = 50):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not available")
    filter_dict = {}
    if q:
        # simple text search on name
        filter_dict = {"name": {"$regex": q, "$options": "i"}}
    docs = get_documents("customer", filter_dict, limit)
    for d in docs:
        d["_id"] = str(d.get("_id"))
    return docs


@app.post("/api/products")
def create_product(product: CheeseProduct):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not available")
    inserted_id = create_document("cheeseproduct", product)
    return {"_id": inserted_id}


@app.get("/api/products")
def list_products(only_active: bool = True, limit: int = 100):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not available")
    filter_dict = {"is_active": True} if only_active else {}
    docs = get_documents("cheeseproduct", filter_dict, limit)
    for d in docs:
        d["_id"] = str(d.get("_id"))
    return docs


@app.post("/api/orders")
def create_order(order: Order):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not available")
    # Compute total; if unit_price not provided, let it be 0 for now
    total = 0.0
    for it in order.items:
        price = it.unit_price if it.unit_price is not None else 0.0
        total += price * float(it.quantity_kg)

    payload = order.model_dump()
    payload["total"] = round(total, 2)
    if payload.get("order_date") is None:
        payload["order_date"] = date.today().isoformat()

    inserted_id = create_document("order", payload)
    return {"_id": inserted_id, "total": payload["total"]}


@app.get("/api/orders")
def list_orders(status: Optional[str] = None, limit: int = 100):
    if db is None:
        raise HTTPException(status_code=500, detail="Database not available")
    filter_dict = {"status": status} if status else {}
    docs = get_documents("order", filter_dict, limit)
    for d in docs:
        d["_id"] = str(d.get("_id"))
    return docs


@app.get("/schema")
def get_schema_definitions():
    # Expose schemas so the viewer can introspect
    return {
        "customer": Customer.model_json_schema(),
        "cheeseproduct": CheeseProduct.model_json_schema(),
        "order": Order.model_json_schema(),
    }


@app.get("/test")
def test_database():
    response = {
        "backend": "✅ Running",
        "database": "❌ Not Available",
        "database_url": None,
        "database_name": None,
        "connection_status": "Not Connected",
        "collections": []
    }

    try:
        if db is not None:
            response["database"] = "✅ Available"
            response["database_url"] = "✅ Configured"
            response["database_name"] = db.name if hasattr(db, 'name') else "✅ Connected"
            response["connection_status"] = "Connected"
            try:
                collections = db.list_collection_names()
                response["collections"] = collections[:10]
                response["database"] = "✅ Connected & Working"
            except Exception as e:
                response["database"] = f"⚠️  Connected but Error: {str(e)[:50]}"
        else:
            response["database"] = "⚠️  Available but not initialized"
    except Exception as e:
        response["database"] = f"❌ Error: {str(e)[:50]}"

    response["database_url"] = "✅ Set" if os.getenv("DATABASE_URL") else "❌ Not Set"
    response["database_name"] = "✅ Set" if os.getenv("DATABASE_NAME") else "❌ Not Set"
    return response


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
