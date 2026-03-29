import sqlite3
conn = sqlite3.connect('db/market.db')

print('--- Total stocks in universe:')
for row in conn.execute("SELECT COUNT(*) FROM nse_universe"):
    print(row)

print('\n--- Search ZOMATO symbol:')
for row in conn.execute("SELECT symbol, company_name FROM nse_universe WHERE symbol LIKE '%ZOMATO%'"):
    print(row)

print('\n--- Search by Z companies (first 10):')
for row in conn.execute("SELECT symbol, company_name FROM nse_universe WHERE symbol LIKE 'Z%' LIMIT 10"):
    print(row)

print('\n--- Paytm search:')
for row in conn.execute("SELECT symbol, company_name FROM nse_universe WHERE LOWER(company_name) LIKE '%paytm%' OR LOWER(company_name) LIKE '%one 97%'"):
    print(row)

conn.close()