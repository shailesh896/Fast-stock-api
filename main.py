from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Allow React frontend to access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# PostgreSQL connection
conn = psycopg2.connect(os.getenv("DATABASE_URL"), cursor_factory=RealDictCursor)
cursor = conn.cursor()

# Fetch NEPSE stock & save
@app.get("/stock/{symbol}")
def get_stock(symbol: str):
    try:
        url = f"https://www.nepalipaisa.com/api/GetStockLive?stockSymbol={symbol}"
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        stock = data["result"]["stocks"][0]

        cursor.execute("""
            INSERT INTO stocks (symbol, company_name, closing_price)
            VALUES (%s, %s, %s)
            ON CONFLICT (symbol)
            DO UPDATE SET closing_price = EXCLUDED.closing_price, last_updated = NOW()
        """, (stock["stockSymbol"], stock["companyName"], stock["closingPrice"]))
        conn.commit()

        return {
            "symbol": stock["stockSymbol"],
            "company": stock["companyName"],
            "price": stock["closingPrice"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Get all saved stocks
@app.get("/stocks")
def get_stocks():
    cursor.execute("SELECT * FROM stocks ORDER BY last_updated DESC")
    return cursor.fetchall()
