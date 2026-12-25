
# backend/main.py
# Purpose: Customer APIs and database operations.

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String

from backend.database import Base, engine, get_db

app = FastAPI(
    title="Customer Manager API",
    root_path="/api"
)

# Allow frontend to communicate with backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"]
)

# Database table model
class CustomerDB(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False)
    mobile = Column(String(20), nullable=False)


# Create database table automatically
Base.metadata.create_all(bind=engine)


# Request validation
class CustomerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    mobile: str = Field(min_length=10, max_length=20)


# Response validation
class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    mobile: str


@app.get("/")
def home():
    return {"message": "Customer Manager API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/customers", response_model=CustomerResponse)
def add_customer(
    customer: CustomerCreate,
    db: Session = Depends(get_db)
):
    new_customer = CustomerDB(
        name=customer.name,
        email=customer.email,
        mobile=customer.mobile
    )

    db.add(new_customer)
    db.commit()
    db.refresh(new_customer)

    return new_customer


@app.get("/customers", response_model=list[CustomerResponse])
def get_customers(db: Session = Depends(get_db)):
    return db.query(CustomerDB).order_by(CustomerDB.id.desc()).all()


@app.delete("/customers/{customer_id}")
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db)
):
    customer = db.query(CustomerDB).filter(
        CustomerDB.id == customer_id
    ).first()

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    db.delete(customer)
    db.commit()

    return {"message": "Customer deleted successfully"}
