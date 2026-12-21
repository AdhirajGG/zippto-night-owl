"""Exercise the actual SQL calendar with one synthetic delivery and 55 empty nights."""
from pathlib import Path
import sqlite3

db = sqlite3.connect(':memory:')
db.executescript("""
CREATE TABLE stores AS SELECT 'A' store_id,'Mumbai' city,1 night_enabled;
CREATE TABLE rates AS SELECT 0 hour,58.0 rider_cost_per_order;
CREATE TABLE costs AS SELECT 0.22 gross_margin_on_goods,7 packaging_cost_per_order,
2300 night_store_cost_per_store_per_night_inr;
CREATE TABLE experiment_assignment AS SELECT 'U' customer_id,'control' experiment_group;
CREATE TABLE orders AS SELECT 'T' order_id,'A' store_id,'U' customer_id,
'Mumbai' city,'2026-09-27T18:30:00Z' created_at,'legacy_pos' source_system,
0 is_test,'DELIVERED' status,500 gmv,0 discount,25 delivery_fee,
10 delivered_minutes,10 promised_minutes;
""")
db.executescript(Path(__file__).with_name('model.sql').read_text())
row = db.execute("""SELECT count(*),sum(n),sum(n=0),sum(fixed),sum(cm)
                    FROM daily WHERE period='Night'""").fetchone()
assert row == (56,1,55,128800,-128730),row
assert db.execute("SELECT ist,timely FROM launch").fetchone()==('2026-09-28 00:00:00',1)
print('PASS: launch midnight, exact promise, 55 empty nights and all 56 fixed charges')
