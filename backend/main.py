# Week 3 - Part 2: Your first FastAPI app
# Start it with:  uvicorn main:app --reload
# Then open:      http://localhost:8000/docs

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import hashlib

app = FastAPI()

# Let the React app talk to this server
# (works for localhost or 127.0.0.1, on any port)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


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


# Step 4: Sign up and log in.
# Users are saved in this dictionary for now, so they are gone
# when the server restarts. TODO: move to PostgreSQL in weeks 5-6.
users = {}


class SignupData(BaseModel):
    name: str
    email: str
    password: str


class LoginData(BaseModel):
    email: str
    password: str


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


@app.post("/signup")
def signup(data: SignupData):
    if data.email in users:
        raise HTTPException(status_code=400, detail="That email is already used")

    users[data.email] = {
        "name": data.name,
        "password": hash_password(data.password),
    }
    return {"message": "Account created", "name": data.name}


@app.post("/login")
def login(data: LoginData):
    user = users.get(data.email)

    if user is None or user["password"] != hash_password(data.password):
        raise HTTPException(status_code=401, detail="Wrong email or password")

    return {"message": "Logged in", "name": user["name"]}