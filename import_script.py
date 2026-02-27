import yfinance as yf
import math
from datetime import datetime
import mysql.connector
from mysql.connector import Error


DB_CONFIG = {
    'host': 'localhost',
    'database': 'probot_value_model',
    'user': 'root',           
    'password': 'root' 
}

TICKER = [
    'AAPL', 
    'MSFT', 
    'SAP.DE', 
    'SIE.DE'
]

def get_db_connection():
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"Error connecting to DB: {e}")
        return None

def insert_company_if_not_exists(cursor, ticker, name=None):
    cursor.execute("""
        SELECT company_id FROM Companies 
        WHERE ticker = %s
    """, (ticker,))
    result = cursor.fetchone()
    if result:
        return result[0]
    
    full_name = name or ticker
    cursor.execute("""
        INSERT INTO Companies (name, ticker)
        VALUES (%s, %s)
    """, (full_name, ticker))
    return cursor.lastrowid

def insert_calculated_values(cursor, company_id, calc_date, profit_value, bottom_value, fair_value):
    assumptions = {
        "model": "ProBot Value Modell (acc-invest.de)",
        "calculation_date": calc_date.strftime('%Y-%m-%d'),
        "note": "Automatisch via yfinance + vereinfachte Gewichtung"
    }
    
    cursor.execute("""
        INSERT INTO CalculatedValues (
            company_id, calculation_date,
            profit_value, bottom_value, fair_value,
            assumptions
        ) VALUES (%s, %s, %s, %s, %s, %s)
    """, (
        company_id,
        calc_date,
        profit_value,
        bottom_value,
        fair_value,
        str(assumptions) 
    ))

def calculate_and_store_probot_values(ticker, tper=15):
    stock = yf.Ticker(ticker)
    info = stock.info
    
    if 'trailingEps' not in info or info['trailingEps'] is None:
        print(f"No valid EPS data for {ticker}")
        return None
    
    eps_current = info.get('trailingEps', 0)
    eps_forward  = info.get('forwardEps', eps_current * 1.05)
    
    try:
        earnings = stock.earnings
        if not earnings.empty and 'Earnings' in earnings.columns:
            shares = info.get('sharesOutstanding', 1)
            eps_hist = earnings['Earnings'] / shares
            eps_hist = eps_hist.dropna().tail(4)
        else:
            eps_hist = []
    except:
        eps_hist = []
    
    eps_values = []
    if len(eps_hist) >= 1:
        eps_values.extend(eps_hist[-2:].values)
    eps_values.append(eps_current)
    eps_values.append(eps_forward)
    
    if len(eps_values) < 2:
        print(f"Not enough EPS-Data for {ticker}")
        return None
    
    weights = [0.15, 0.25, 0.30, 0.30][-len(eps_values):]
    feps = sum(w * e for w, e in zip(weights, eps_values))
    
    changes = []
    for i in range(1, len(eps_values)):
        if eps_values[i-1] != 0:
            change_pct = (eps_values[i] - eps_values[i-1]) / abs(eps_values[i-1]) * 100
            changes.append(change_pct)
    
    cagr = sum(changes) / len(changes) if changes else 0
    
    fper = (tper + cagr) / 2
    
    profit_value = feps * fper
    
    revenue_ttm = info.get('revenueTTM', 0) or info.get('totalRevenue', 0)
    net_income_ttm = info.get('netIncomeToCommonTTM', 0)
    shares = info.get('sharesOutstanding', 1)
    
    if revenue_ttm > 0:
        net_margin = net_income_ttm / revenue_ttm
    else:
        net_margin = 0
    
    kuv_approx = max(0.5, 10 * net_margin)
    
    revenue_per_share = revenue_ttm / shares
    book_value_ps = info.get('bookValue', 0)
    
    bottom_value = revenue_per_share * kuv_approx + book_value_ps
    
    if profit_value > 0 and bottom_value > 0:
        fair_value = math.sqrt(profit_value * bottom_value)
    else:
        fair_value = 0
    
    result = {
        'ticker': ticker,
        'date': datetime.now().date().isoformat(),
        'feps': round(feps, 4),
        'cagr': round(cagr, 2),
        'fper': round(fper, 2),
        'profit_value': round(profit_value, 2),
        'bottom_value': round(bottom_value, 2),
        'fair_value': round(fair_value, 2),
        'current_price': round(info.get('currentPrice', 0), 2),
        'margin_of_safety': round((fair_value - info.get('currentPrice', 0)) / fair_value * 100, 1)
        if fair_value > 0 else None
    }
    
    print("Calculated values:")
    print(result)
    
    conn = get_db_connection()
    if not conn:
        return result
    
    try:
        cursor = conn.cursor()
        company_id = insert_company_if_not_exists(cursor, ticker, info.get('longName'))
        
        insert_calculated_values(
            cursor, company_id,
            datetime.now().date(),
            profit_value, bottom_value, fair_value
        )
        
        conn.commit()
        print(f"Successfully saved company (company_id={company_id})")
        
    except Error as e:
        print(f"DB-Error: {e}")
        conn.rollback()
    finally:
        cursor.close()
        conn.close()
    
    return result


if __name__ == "__main__":
    for tick in TICKER:
        print(f"\n=== {tick} ===")
        calculate_and_store_probot_values(tick, tper=18) # TODO tper