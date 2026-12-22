"""Run after build.py. Compare the SQL outputs to the raw-file Pandas audit."""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

if not __debug__:
    raise RuntimeError('Run without -O')
base = Path(__file__).resolve().parent
data = base/'data'
sys.argv = [sys.argv[0],sys.argv[1],str(data)]
import audit as ref  # also checks the entire daily table against Pandas

def load(name):
    return pd.read_csv(data/(name+'.csv'))

x,u = ref.x,ref.u
net = (x.gmv-x.refunds).groupby(x.city).sum().sort_values(ascending=False)
city = ref.parts[0].groupby('city').sum(numeric_only=True)
worst = (city.cm/city.n).sort_values()
def bands(field,calculate):
    return [dict(period=period,**{field:calculate(g)}) for period,g in x.groupby('period')]

def margin(g):
    fixed = 56*ref.stores.night_enabled.sum()*2300 if g.period.iloc[0]=='Night' else 0
    return (g.variable.sum()-fixed)/len(g)

expected = [
    [dict(delivered=len(ref.d))],
    [dict(market=k,net_gmv=v) for k,v in net.items()],
    [dict(night_pct=100*len(ref.night)/len(x))],
    bands('aov',lambda g:g.gmv.mean()),
    bands('on_time_pct',lambda g:100*g.ontime.mean()),
    bands('cm_each',margin),
    [dict(city=worst.index[0],cm_each=worst.iloc[0])],
    [dict(repeat_pct=100*u.n.ge(2).sum()/u.n.gt(0).sum())],
    bands('refund_pct',lambda g:100*g.refunds.sum()/g.gmv.sum()),
    [dict(removed=ref.o.order_id.duplicated().sum())],
    [dict(utc=ref.utc.sum())],
    [dict(f=ref.f.n.mean(),c=ref.c.n.mean(),lift_pct=100*(ref.ratio-1))]
]
answers = load('answers')
assert list(answers.id)==list(range(1,13))
sql = (base/'answers.sql').read_text().strip()
assert sql=='\n'.join(answers.sql)
for row,truth in zip(answers.itertuples(),expected):
    actual = pd.DataFrame(json.loads(row.answer))
    if 'period' in actual:
        actual = actual.sort_values('period').reset_index(drop=True)
    pd.testing.assert_frame_equal(actual,pd.DataFrame(truth),atol=1e-6,rtol=0,
                                  check_dtype=False,obj=f'Q{row.id}')
print('PASS all 12 SQL answers, labels, city ranking and query text')

effects = load('effects').set_index('metric')
for name,col in [('nights','n'),('conversion_pct','conversion'),('cm','variable'),
                 ('weekly_change','decay'),('daytime','day'),('prior','prior')]:
    a,b = ref.f[col],ref.c[col]
    test = stats.ttest_ind(a,b,equal_var=False)
    row = effects.loc[name]
    np.testing.assert_allclose([row.free,row.control,row.effect,row.low95,row.high95],
                               [a.mean(),b.mean(),a.mean()-b.mean(),*test.confidence_interval()])
    np.testing.assert_allclose(float(row.p),test.pvalue,rtol=1e-8)
for name,col in [('aov','sales'),('variable_cm_per_order','variable')]:
    # Equivalent delta variance via the sample covariance matrix of totals and counts.
    variance = 0
    means = []
    for arm in [ref.f,ref.c]:
        rate = arm[col].sum()/arm.n.sum()
        means.append(rate)
        grad = np.array([1,-rate])/arm.n.mean()
        variance += grad @ arm[[col,'n']].cov().to_numpy() @ grad / len(arm)
    row = effects.loc[name]
    diff = means[0]-means[1]
    np.testing.assert_allclose([row.free,row.control,row.effect,row.low95,row.high95],
        [*means,diff,*stats.norm.interval(.95,loc=diff,scale=np.sqrt(variance))])
print('PASS assignment-level effects and ratio intervals')

repeat = load('repeat')
assert len(repeat)==864
orders = x.assign(arm=x.customer_id.map(u.experiment_group))
for (period,start,end),block in repeat.groupby(['period','start','end']):
    selected = orders[orders.week.between(start,end)]
    if period!='Both':
        selected = selected[selected.period==period]
    counts = selected.groupby(['city','arm','customer_id']).size()
    actual = block.set_index(['city','arm']).sort_index()
    for name,threshold in [('buyers',1),('repeaters',2)]:
        truth = counts.ge(threshold).groupby(level=[0,1]).sum()
        pd.testing.assert_series_equal(actual[name],truth,check_names=False,check_dtype=False)
assert load('forecast').orders.tolist()==[3538]*4
np.testing.assert_allclose(load('backtest').holdout_mae,[32,105.5,195.75])
print('PASS all 864 repeat segments and forecast regression checks')
