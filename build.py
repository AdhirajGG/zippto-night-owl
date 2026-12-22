"""Build public aggregates from v1.1. No customer IDs leave the analysis."""
from pathlib import Path
import json
import sqlite3
import sys

import numpy as np
import pandas as pd
from scipy import stats

if not __debug__:
    raise RuntimeError('Run without -O')
base = Path(__file__).resolve().parent
raw = Path(sys.argv[1])
out = base / 'data'
out.mkdir(exist_ok=True)
db = sqlite3.connect(':memory:')
for name in ['orders','stores','cost_rider_by_hour','experiment_assignment','customers']:
    table = 'rates' if name.startswith('cost') else name
    pd.read_csv(raw / (name+'.csv')).to_sql(table,db,index=False)
pd.DataFrame([json.loads((raw/'cost_sheet.json').read_text())]).to_sql('costs',db,index=False)
db.executescript((base/'model.sql').read_text())

def query(sql):
    return pd.read_sql_query(sql,db)

def save(name,frame):
    frame.to_csv(out/(name+'.csv'),index=False,lineterminator='\n')

questions = (raw/'questions.md').read_text(encoding='utf8').splitlines()
questions = [line.split('. ',1)[1] for line in questions if line.partition('.')[0].isdigit()]
queries = [q.strip()+';' for q in (base/'answers.sql').read_text().split(';') if q.strip()]
assert len(questions)==len(queries)==12
answers = []
for i,(question,sql) in enumerate(zip(questions,queries),1):
    result = query(sql)
    answers.append([i,question,json.dumps(result.to_dict('records')),sql])
save('answers',pd.DataFrame(answers,columns=['id','question','answer','sql']))
daily = query('SELECT * FROM daily ORDER BY dt,store_id,period')
save('daily',daily)

# Allocate shared cost before filtering. Empty slots remain visible as unallocated.
arms = query("""
WITH grouped AS (
 SELECT dt,store_id,period,experiment_group arm,count(*) n,sum(gmv) sales,
 sum(refund) refunds,sum(discount) discounts,sum(delivery_fee) fees,
 sum(revenue) rev,sum(rider) riders,sum(pack) packs,sum(timely) ontime
 FROM launch JOIN experiment_assignment USING(customer_id) GROUP BY 1,2,3,4
)
SELECT d.dt,d.city,d.store_id,d.period,coalesce(g.arm,'unallocated') arm,
 coalesce(g.n,0) n,coalesce(g.sales,0) sales,coalesce(g.refunds,0) refunds,
 coalesce(g.discounts,0) discounts,coalesce(g.fees,0) fees,coalesce(g.rev,0) rev,
 coalesce(g.riders,0) riders,coalesce(g.packs,0) packs,coalesce(g.ontime,0) ontime,
 CASE WHEN d.n=0 THEN d.fixed ELSE d.fixed*g.n*1.0/d.n END fixed
FROM daily d LEFT JOIN grouped g USING(dt,store_id,period) ORDER BY 1,3,4,5
""")
arms['cm'] = arms.rev-arms.riders-arms.packs-arms.fixed
keys = ['dt','city','store_id','period']
totals = arms.groupby(keys).sum(numeric_only=True)
np.testing.assert_allclose(totals,daily.set_index(keys).sort_index()[totals.columns],atol=1e-6,rtol=0)
save('daily_arm',arms)

# Users belong to one city and one assignment. Count each once across a whole week range.
assert query('SELECT count(*) FROM launch JOIN customers USING(customer_id) WHERE market!=customers.city').iat[0,0]==0
u = query("""
SELECT users.*,city,coalesce(sales,0) sales,coalesce(cm,0) cm
FROM users JOIN customers USING(customer_id) LEFT JOIN (
 SELECT customer_id,sum(gmv) sales,sum(revenue-rider-pack) cm
 FROM launch WHERE period='Night' GROUP BY customer_id
) USING(customer_id) ORDER BY customer_id
""").set_index('customer_id')
assert len(u)==42000 and u.index.is_unique and u.nights.sum()==29343
counts = query('SELECT customer_id,period,week,count(*) n FROM launch GROUP BY 1,2,3')
weeks = {}
repeat = []
for band in ['Night','Day','Both']:
    sub = counts if band=='Both' else counts[counts.period==band]
    matrix = sub.groupby(['customer_id','week']).n.sum().unstack(fill_value=0).reindex(u.index,fill_value=0)
    weeks[band] = matrix
    for start in range(1,9):
        for end in range(start,9):
            n = matrix.loc[:,start:end].sum(axis=1)
            segment = u[['city','arm']].assign(buyers=n.gt(0),repeaters=n.ge(2))
            repeat.append(segment.groupby(['city','arm'],as_index=False).sum().assign(
                period=band,start=start,end=end))
save('repeat',pd.concat(repeat))
w = weeks['Night']
assert w.sum(axis=1).equals(u.nights)
u['conversion_pct'] = 100.0*u.nights.gt(0)
u['weekly_change'] = w.loc[:,5:8].mean(axis=1)-w.loc[:,1:4].mean(axis=1)
u['day_change'] = u.daytime-u.prior
f,c = [u[u.arm==arm] for arm in ['free_delivery','control']]
assert len(f)+len(c)==42000 and f.fee.eq(0).all() and c.fee.eq(25*c.nights).all()
save('experiment',u.groupby('arm').agg(assigned=('arm','size'),orders=('nights','sum'),
    buyers=('nights',lambda s:s.gt(0).sum()),orders_per_user=('nights','mean'),
    variable_cm_per_user=('cm','mean')).reset_index())
save('balance',pd.DataFrame({'test':['50/50 exact binomial','city chi-square'],
    'p':[stats.binomtest(len(f),len(u)).pvalue,stats.chi2_contingency(pd.crosstab(u.city,u.arm)).pvalue]}))

rows = []
def welch(label,x,y):
    test = stats.ttest_ind(x,y,equal_var=False)
    rows.append([label,x.mean(),y.mean(),x.mean()-y.mean(),*test.confidence_interval(),test.pvalue,'Welch'])

for metric in ['nights','conversion_pct','cm','prior','daytime','weekly_change']:
    welch(metric,f[metric],c[metric])
for week in w:
    welch('week_'+str(week),w.loc[f.index,week],w.loc[c.index,week])

# Ratio of user means. Estimate AOV uncertainty with one residual per user.
z = stats.norm.ppf(.975)
for label,col in [('aov','sales'),('variable_cm_per_order','cm')]:
    rates = [g[col].sum()/g.nights.sum() for g in [f,c]]
    se = np.sqrt(sum((g[col]-rate*g.nights).var()/len(g)/g.nights.mean()**2
                     for g,rate in zip([f,c],rates)))
    diff = rates[0]-rates[1]
    p = 2*stats.norm.sf(abs(diff/se))
    rows.append([label,*rates,diff,diff-z*se,diff+z*se,p or '<1e-300','user delta'])
ratio = f.nights.mean()/c.nights.mean()
se = np.sqrt(sum(g.nights.var()/len(g)/g.nights.mean()**2 for g in [f,c]))
limits = 100*(ratio*np.exp(np.array([-z,z])*se)-1)
rows.append(['lift_pct',f.nights.mean(),c.nights.mean(),100*(ratio-1),*limits,
             2*stats.norm.sf(abs(np.log(ratio)/se)),'log ratio'])
columns = ['metric','free','control','effect','low95','high95','p','method']
save('effects',pd.DataFrame(rows,columns=columns))
rows.clear()
for metric in ['daytime','day_change']:
    welch(metric,u.loc[u.nights>0,metric],u.loc[u.nights==0,metric])
save('day_cohorts',pd.DataFrame(rows,columns=['metric','night_buyers','others']+columns[3:]))
v = w.sum().to_numpy()
scores = []
for k in [1,2,4]:
    mae = np.mean([abs(v[i]-v[i-k:i].mean()) for i in range(4,8)])
    scores.append([k,mae,np.mean(abs(v[4:]-v[4-k:4].mean())),v[-k:].mean()])
save('backtest',pd.DataFrame(scores,columns=['window','rolling_mae','holdout_mae','weekly_forecast']))
save('forecast',pd.DataFrame({'week_start':pd.date_range('2026-11-23',periods=4,freq='7D'),
                             'orders':min(scores,key=lambda row:row[1])[-1]}))
# Counts here are measured at different stages and should not be added together.
save('quality',query("""
SELECT count(*) raw_rows, sum(city<>market) raw_city_fixes,
 sum(created_at LIKE '%Z') raw_utc,
 sum((substr(created_at,12,2)<'04')<>(time(ist)<'04:00:00')) raw_band_changes,
 count(*)-count(DISTINCT order_id) duplicates,
 count(DISTINCT order_id) unique_events,
 count(DISTINCT order_id)-(SELECT count(*) FROM events) tests_after_dedup,
 (SELECT count(*) FROM events WHERE status='CANCELLED') cancellations_after_tests,
 (SELECT count(*) FROM refund_totals) credited_parents,
 (SELECT count(*) FROM delivered) delivered,
 (SELECT count(*) FROM launch) launch_orders,
 (SELECT count(*) FROM daily WHERE period='Night' AND n=0) empty_nights
FROM normalized
"""))

db.close()
print('Built answer table, operating data, experiment and bonus files.')
