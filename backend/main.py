from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import hashlib

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Hello from my Financial Decision Assistant!"}

@app.get("/hello/{name}")
def say_hello(name: str):
    return {"message": f"Hello, {name}!"}


# BaseModel describes what data we expect.
class Purchase(BaseModel):
    item_name: str
    price: float
    category: str
    savings: float


@app.post("/check-purchase")
def check_purchase(purchase: Purchase):
    if purchase.price <= purchase.savings:
        answer = "You can afford this."
    else:
        still_need = purchase.price - purchase.savings
        answer = f"You need to save ${still_need:,.2f} more first."

    return {
        "item": purchase.item_name,
        "category": purchase.category, 
        "answer": answer,
    }


#sign up and login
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

@app.get("/dashboard")
def dashboard():
    return {
        "savings": 4200,
        "monthly_spending": 1730,
        "transactions": [
            {"place": "Publix", "amount": 74.21},
            {"place": "Uber", "amount": 18.42},
            {"place": "Amazon", "amount": 42.99},
            {"place": "Chipotle", "amount": 13.50},
        ],
    }