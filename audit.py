"""Independent v1.1 cross-check. Run without -O so assertions stay active."""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

root = Path(sys.argv[1])
def read(name):
    return pd.read_csv(root / (name + '.csv'))

o = read('orders')
stores = read('stores').set_index('store_id')
customers = read('customers').set_index('customer_id')
riders = read('riders').set_index('rider_id')
a = read('experiment_assignment').set_index('customer_id')
rates = read('cost_rider_by_hour').set_index('hour')
cost = json.loads((root / 'cost_sheet.json').read_text())
assert all(t.index.is_unique for t in (stores,customers,riders,a,rates))
assert set(rates.index) == set(range(24))
assert set(a.index) == set(customers.index) and len(a) == 42000
assert a.assigned_at.eq('2026-09-28').all()
print('Raw, exact repeats, repeated IDs, raw tests',len(o),o.duplicated().sum(),
      o.order_id.duplicated().sum(),o.is_test.sum())
city = o.store_id.map(stores.city)
assert city.notna().all()
for key,dim in [('customer_id',customers),('rider_id',riders)]:
    missing = ~o[key].isin(dim.index)
    if key == "customer_id":
        assert missing.equals(o.is_test)
    else:
        assert not missing.any()
    print(key, 'city disagreements', ((o[key].map(dim.city)!=city)&~o.is_test).sum())
print(pd.crosstab(o.city,city))
print('Raw city corrections', (city!=o.city).sum())
utc = o.created_at.str.endswith('Z')
assert utc.equals(o.source_system.eq('legacy_pos'))
clock = pd.to_datetime(o.created_at.str.rstrip('Z'),format='mixed')
ist = clock + pd.to_timedelta(utc.astype(int)*330,unit='m')
print('UTC, date changes, band changes, launch changes', utc.sum(),
      (clock.dt.date!=ist.dt.date).sum(), ((clock.dt.hour<4)!=(ist.dt.hour<4)).sum(),
      ((clock>='2026-09-28')!=(ist>='2026-09-28')).sum())
print(o.loc[o.order_id.eq('O0000129'),['order_id','created_at','city']].assign(local=ist))
# Require agreement across all meaningful fields before keeping any copy.
events = o.assign(city=city,created_at=ist).drop(columns='source_system').drop_duplicates()
assert events.order_id.is_unique
print(pd.crosstab(events.status,events.is_test))
events = events[~events.is_test]
r = events[events.status=='REFUNDED'].copy()
assert r.order_id.str.endswith('-R').all() and r.gmv.lt(0).all()
r.index = r.order_id.str.removesuffix('-R')
d = events[events.status=='DELIVERED'].set_index('order_id').copy()
assert r.index.isin(d.index).all() and r.customer_id.eq(d.loc[r.index,'customer_id']).all()
d['refunds'] = (-r.gmv.groupby(level=0).sum()).reindex(d.index,fill_value=0)
assert d.refunds.le(d.gmv).all() and d.delivered_minutes.notna().all()
assert (len(o),len(events),len(r),len(d)) == (340249,335647,10005,316981)
prior = d[d.created_at<'2026-09-28']
assert prior.created_at.dt.hour.ge(4).all()
x = d[d.created_at>='2026-09-28'].copy()
x['dt'] = x.created_at.dt.normalize()
x['period'] = np.where(x.created_at.dt.hour<4,'Night','Day')
x['week'] = (x.dt-pd.Timestamp('2026-09-28')).dt.days//7+1
x['rev'] = cost['gross_margin_on_goods']*(x.gmv-x.discount)+x.delivery_fee
x['riders'] = x.created_at.dt.hour.map(rates.rider_cost_per_order)
x['packs'] = cost['packaging_cost_per_order']
x['variable'] = x.rev-x.riders-x.packs
x['ontime'] = x.delivered_minutes<=x.promised_minutes
x['n'] = 1
x['sales'],x['fees'],x['discounts'] = x.gmv,x.delivery_fee,x.discount
night = x[x.period=='Night']
day = x[x.period=='Day']
print('Night share %',100*len(night)/len(x))
print((x.gmv-x.refunds).groupby(x.city).sum().sort_values(ascending=False))
keys = ['dt','store_id','period']
cols = 'n sales refunds discounts fees rev riders packs ontime'.split()
parts = []
for period,ids in [('Night',stores.index[stores.night_enabled]),('Day',stores.index)]:
    idx = pd.MultiIndex.from_product([pd.date_range('2026-09-28','2026-11-22'),ids,[period]],names=keys)
    grid = x[x.period==period].groupby(keys)[cols].sum().reindex(idx,fill_value=0)
    grid['fixed'] = cost['night_store_cost_per_store_per_night_inr'] if period=='Night' else 0
    grid['cm'] = grid.rev-grid.riders-grid.packs-grid.fixed
    grid['city'] = grid.index.get_level_values('store_id').map(stores.city)
    parts.append(grid)
    t = grid.sum(numeric_only=True)
    print(period,len(grid),'empty',grid.n.eq(0).sum(),'CM',t.cm,'refund %',100*t.refunds/t.sales)
    print(t/t.n)
    b = grid.groupby('city').sum(numeric_only=True)
    print(b.assign(per_order=b.cm/b.n,breakeven=cost['night_store_cost_per_store_per_night_inr'] * (period=='Night')/((b.cm+b.fixed)/b.n))[['n','cm','per_order','breakeven']])
ledger = pd.concat(parts).sort_index()
assert ledger.n.sum()==len(x)
if len(sys.argv)>2:
    saved = pd.read_csv(Path(sys.argv[2])/'daily.csv',parse_dates=['dt']).set_index(keys).sort_index()
    pd.testing.assert_frame_equal(ledger,saved[ledger.columns],check_dtype=False,atol=1e-6,rtol=0)
    print('Every daily ledger row matches.')

# Assignment is the sampling unit. Keep non-buyers in every arm.
u = a.join(customers.city).join(night.groupby('customer_id')[['n','sales','variable']].sum())
u['day'] = day.groupby('customer_id').size()
u['prior'] = prior.groupby('customer_id').size()
w = pd.crosstab(night.customer_id,night.week).reindex(u.index,fill_value=0)
u['decay'] = w.loc[:,5:8].mean(axis=1)-w.loc[:,1:4].mean(axis=1)
u = u.fillna(0)
u['conversion'] = 100.0*(u.n>0)
u['change'] = u.day-u.prior
free = u.experiment_group.eq('free_delivery')
assert night.delivery_fee.eq(night.customer_id.map(free).map({True:0,False:25})).all()
print('Repeat', (u.n>=2).sum(),(u.n>0).sum(),100*(u.n>=2).sum()/(u.n>0).sum())
print('Split and city p',stats.binomtest(int(free.sum()),len(u)).pvalue,
      stats.chi2_contingency(pd.crosstab(free,u.city)).pvalue)
print('Weekly orders',w.groupby(free).sum())
def compare(label,y,group=free):
    f,c = y[group],y[~group]
    test = stats.ttest_ind(f,c,equal_var=False)
    print(label,*['%.7g'%v for v in (f.mean(),c.mean(),f.mean()-c.mean(),
                                     *test.confidence_interval(),test.pvalue)])
print('Metric, free, control, difference, 95% limits, two-sided p')
for col in ['prior','conversion','n','variable','decay','day']:
    compare(col,u[col])
for col in ['day','change']:
    compare('buyers vs others '+col,u[col],u.n>0)
f,c = u[free],u[~free]
ratio = f.n.mean()/c.n.mean()
se = np.sqrt(sum(g.n.var()/len(g)/g.n.mean()**2 for g in [f,c]))
print('Lift and CI %',100*(ratio-1),100*(ratio*np.exp(np.array([-1,1])*1.96*se)-1))
# AOV is a ratio of totals. Linearize within user so repeat orders stay together.
for col in ['sales','variable']:
    means,variances = [],[]
    for g in [f,c]:
        rate = g[col].sum()/g.n.sum()
        means.append(rate)
        variances.append((g[col]-rate*g.n).var()/len(g)/g.n.mean()**2)
    diff = means[0]-means[1]
    se = np.sqrt(sum(variances))
    print(col,'per order',means,diff,diff+np.array([-1,1])*1.96*se,2*stats.norm.sf(abs(diff/se)) if abs(diff/se)<35 else "p < 1e-250")
# Compare one-step performance with a four-week holdout at week 4.
volume = w.sum().to_numpy()
print(volume)
for k in [1,2,4]:
    errors = [abs(volume[i]-volume[i-k:i].mean()) for i in range(4,8)]
    print(k,'weekly MAE',np.mean(errors),'holdout MAE',np.abs(volume[4:]-volume[4-k:4].mean()).mean(),
          'next four total',volume[-k:].mean()*4)
print('Independent calculations complete')
