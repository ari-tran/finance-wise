# Week 3 - Part 2: Your first FastAPI app
# Start it with:  uvicorn main:app --reload
# Then open:      http://localhost:8000/docs

from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


# Step 1: The simplest route. Open http://localhost:8000/
@app.get("/")
def home():
    return {"message": "Hello from my Financial Decision Assistant!"}


# Step 2: A route with a value in the URL.
# Try: http://localhost:8000/hello/Arianna
@app.get("/hello/{name}")
def say_hello(name: str):
    return {"message": f"Hello, {name}!"}


# Step 3: Receive data (a POST request).
# BaseModel describes what data we expect.
class Purchase(BaseModel):
    item_name: str
    price: float
    savings: float


@app.post("/check-purchase")
def check_purchase(purchase: Purchase):
    if purchase.price <= purchase.savings:
        answer = "You can afford this."
    else:
        answer = "You need to save more first."

    return {
        "item": purchase.item_name,
        "answer": answer,
    }
