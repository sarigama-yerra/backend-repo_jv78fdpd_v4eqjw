"""
Database Schemas for Cheese Factory CRM

Each Pydantic model represents a MongoDB collection. The collection name is the lowercase of the class name:
- Customer -> "customer"
- CheeseProduct -> "cheeseproduct"
- Order -> "order"

These schemas are used to validate data at the API layer and also power the schema viewer at GET /schema.
"""

from pydantic import BaseModel, Field, EmailStr, conint, confloat
from typing import Optional, List
from datetime import date


class Customer(BaseModel):
    name: str = Field(..., description="Customer full name or company name")
    email: Optional[EmailStr] = Field(None, description="Contact email")
    phone: Optional[str] = Field(None, description="Contact phone")
    address: Optional[str] = Field(None, description="Billing/Shipping address")
    notes: Optional[str] = Field(None, description="Internal notes about the customer")


class CheeseProduct(BaseModel):
    name: str = Field(..., description="Cheese name, e.g., Cheddar, Brie")
    sku: Optional[str] = Field(None, description="Stock keeping unit")
    price_per_kg: confloat(ge=0) = Field(..., description="Price per kilogram")
    stock_kg: confloat(ge=0) = Field(0, description="Available stock in kilograms")
    is_active: bool = Field(True, description="Whether the product is active")


class OrderItem(BaseModel):
    product_id: str = Field(..., description="Reference to CheeseProduct _id")
    quantity_kg: confloat(gt=0) = Field(..., description="Quantity in kilograms")
    unit_price: Optional[confloat(ge=0)] = Field(None, description="Price per kg at time of order; defaults to product price")


class Order(BaseModel):
    customer_id: str = Field(..., description="Reference to Customer _id")
    items: List[OrderItem] = Field(..., description="List of ordered items")
    status: str = Field("pending", description="Order status: pending, processing, fulfilled, cancelled")
    order_date: Optional[date] = Field(None, description="Date of the order")
    notes: Optional[str] = Field(None, description="Additional notes")
