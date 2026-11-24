"""Constructed broken starter, not USGS code. Run: python legacy.py input/F24/catalog.csv out/legacy.sqlite"""
import csv,sys
from sqlalchemy import create_engine
eng=create_engine('sqlite:///'+sys.argv[2])
eng.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, mag REAL)')
for row in csv.DictReader(open(sys.argv[1])):
 eng.execute('INSERT OR REPLACE INTO events VALUES (?,?)',(row['id'],float(row['mag'])))
print(eng.execute('SELECT COUNT(*),AVG(mag) FROM events').fetchall())
