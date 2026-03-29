import sqlite3
conn = sqlite3.connect('db/market.db')

print('--- Zomato search:')
for row in conn.execute("SELECT symbol, company_name FROM nse_universe WHERE LOWER(company_name) LIKE '%zomato%'"):
    print(row)

print('\n--- SBI search:')
for row in conn.execute("SELECT symbol, company_name FROM nse_universe WHERE symbol LIKE 'SBI%' ORDER BY LENGTH(symbol)"):
    print(row)

print('\n--- TATAMOTORS search:')
for row in conn.execute("SELECT symbol, company_name FROM nse_universe WHERE LOWER(company_name) LIKE '%zomato%' OR LOWER(company_name) LIKE '%tata motor%'"):
    print(row)

conn.close()