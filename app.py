"""Zippto executive dashboard. Run with python -m streamlit run app.py."""
from pathlib import Path
import re
from html import escape
from itertools import count
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Night Owl · Zippto", layout="wide")
DATA = Path(__file__).parent / "data"
NIGHT, DAY, INK = "#234E70", "#648FFF", "#252A34"
GREEN, RED, AMBER, GRID = "#21835B", "#C44536", "#D97706", "#E2E5EA"
ARMS = {"All groups":None, "Free delivery":"free_delivery", "Control":"control"}

def read(name):
    return pd.read_csv(DATA / (name + ".csv"))

d = read("daily_arm")
d["week"] = (pd.to_datetime(d.dt)-pd.Timestamp("2026-09-28")).dt.days//7+1
repeat = read("repeat")
cities = sorted(d.city.unique())

def select(city, band, start, end, arm):
    data = d[d.week.between(start,end)]
    users = repeat[(repeat.start==start)&(repeat.end==end)&(repeat.period==band)]
    if band!="Both":
        data = data[data.period==band]
    if city:
        data,users = data[data.city.isin(city)],users[users.city.isin(city)]
    if arm:
        data,users = data[data.arm==arm],users[users.arm==arm]
    return data,users

def summary(x,key):
    g = x.groupby(key).sum(numeric_only=True)
    n = g.n.replace(0,float("nan"))
    return pd.DataFrame({"Orders":g.n,"GMV ₹":g.sales,"Net GMV ₹":g.sales-g.refunds,
        "AOV ₹":g.sales/n,"CM ₹":g.cm,"CM/order ₹":g.cm/n,
        "On time %":100*g.ontime/n,"Refund %":100*g.refunds/g.sales}).round(2)


def indian(value, places=0):
    whole, _, decimals = f"{abs(value):.{places}f}".partition(".")
    prefix = whole[:-3]
    pairs = [prefix[max(0,i-2):i] for i in range(len(prefix),0,-2)]
    return ("−" if value<0 else "") + ",".join(pairs[::-1]+[whole[-3:]]) + ("."+decimals if places else "")

def money(value, places=2):
    return ("−" if value<0 else "") + "₹" + indian(abs(value),places)

def display(name,value):
    if pd.isna(value):
        return "—"
    if "₹" in name:
        return money(value)
    if "%" in name:
        return indian(value,2)+"%"
    return indian(value)

def tone(v):
    return "loss" if v<0 else "profit" if v>0 else ""

def html(content):
    st.markdown(content,unsafe_allow_html=True)

def kpis(*items):
    cards = "".join(f'<div class="tile"><span>{escape(label)}</span><strong class="{style}">{escape(value)}</strong></div>'
                    for label,value,style in items)
    html(f'<div class="tiles" style="--count:{len(items)}">{cards}</div>')

def table(headers, rows):
    head = "".join(f"<th>{escape(str(h))}</th>" for h in headers)
    body = ""
    for row in rows:
        cells = []
        for header,value in zip(headers,row):
            style = ""
            if "CM" in header and str(value).startswith(("₹","−₹")):
                style = "loss" if str(value).startswith("−") else "profit"
            cells.append(f'<td class="{style}">{escape(str(value))}</td>')
        body += "<tr>"+"".join(cells)+"</tr>"
    html(f'<div class="matrix" tabindex="0"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')

def operating_table(g,label):
    table([label]+[name.replace(" ₹","").replace(" %","") for name in g],
          [[idx]+[display(k,v) for k,v in row.items()] for idx,row in g.iterrows()])

def chart(fig,height=245,left=54,right=28,bottom=36,legend=False):
    fig.update_layout(height=height,autosize=True,showlegend=legend,
        margin=dict(l=left,r=right,t=36 if legend else 22,b=bottom),
        legend=dict(orientation="h",y=1.16,x=0,font_size=12),
        paper_bgcolor="white",plot_bgcolor="white",hovermode="closest",
        hoverlabel=dict(bgcolor="white",font_color=INK,bordercolor=NIGHT),
        font=dict(family="Arial, sans-serif",size=12,color=INK),bargap=.5)
    fig.update_yaxes(automargin=True,gridcolor=GRID,zerolinecolor="#939DA9")
    fig.update_xaxes(automargin=True,showgrid=False,zerolinecolor="#939DA9")
    st.plotly_chart(fig,theme=None,width="stretch",config={"displayModeBar":False,"responsive":True})

def title(text):
    html(f'<div class="section">{escape(text)}</div>')

panels = count()

def panel():
    return st.container(key=f"chartpanel{next(panels)}",border=True,gap="small")

def note(text):
    html(f'<div class="note">{escape(text)}</div>')

def line_chart(series,labels,fmt,legend=False):
    fig = go.Figure()
    for name,values,color,dash,symbol in series:
        text = [fmt(v) for v in values]
        fig.add_scatter(x=labels,y=values,name=name,mode="lines+markers"+("+text" if len(series)==1 else ""),
            text=[v if i in (0,len(text)-1) else "" for i,v in enumerate(text)],
            customdata=text,textposition="top center",cliponaxis=False,
            marker=dict(size=7,symbol=symbol),line=dict(width=2.4,color=color,dash=dash),
            hovertemplate=name+" · %{x}<br>%{customdata}<extra></extra>")
    fig.update_xaxes(type="category",range=[-.35,len(labels)-.65])
    fig.update_yaxes(rangemode="tozero",tickformat=",.0f")
    chart(fig,legend=legend)

html("""<style>
.block-container{max-width:1580px;padding:3.6rem 2.1rem 1rem}
[class*="st-key-chartpanel"]{background:#fff;border-radius:4px}
.note{padding:5px 0}
.section{padding:3px 0}
[data-testid="stTabs"] [role=tablist]{gap:1.4rem}
[data-testid="stTabs"] [role=tab] p, [data-testid="stWidgetLabel"] p{font-size:13px;font-weight:600}
[data-testid="stTabs"] [role=tab]{height:36px}
[data-testid="stTabs"] [role=tabpanel]{padding-top:.55rem}
.head{display:flex;align-items:baseline;justify-content:space-between;gap:6px;flex-wrap:wrap;border-bottom:1px solid #E2E5EA;padding-bottom:7px}
.head b{color:#234E70;font-size:21px;letter-spacing:-.45px}
.head span,.note,.tile span{color:#515D6D;font-size:13px;line-height:1.45}
.section{font-size:15px;font-weight:650;color:#252A34}
.tiles{margin-bottom:6px;display:grid;grid-template-columns:repeat(var(--count),minmax(0,1fr));gap:9px}
.tile,.matrix{border:1px solid #E2E5EA;background:white;border-radius:4px}
.tile{padding:9px 12px}
.tile strong{display:block;font-size:clamp(17px,1.55vw,25px);letter-spacing:-.45px;font-weight:650;line-height:1.5}
.tile,.matrix{font-variant-numeric:tabular-nums}
.profit{color:#21835B}.loss{color:#C44536}
.matrix{overflow-x:auto}
.matrix table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:13px}
.matrix :is(td,th){text-align:right;padding:7px 11px;border:0;border-bottom:1px solid #E2E5EA}
.matrix :is(td,th):first-child{text-align:left}
.matrix th{color:#234E70;background:#F5F6F8;font-weight:650}
.matrix tr:last-child td{border-bottom:0}
.matrix tbody tr:hover td{background:#F5F6F8}
@media(max-width:1120px){.tiles{grid-template-columns:repeat(auto-fit,minmax(155px,1fr))}.block-container{padding-inline:1rem}}
@media(max-width:760px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.tile{padding:7px}.block-container{padding-inline:.7rem}.head b{font-size:18px}.tile strong{font-size:16px}}
</style>
<div class="head"><b>Zippto &nbsp; / &nbsp; Night Owl performance</b><span>28 Sep – 22 Nov 2026 &nbsp; · &nbsp; Night 00:00–03:59 IST</span></div>""")
ops,econ,people,experiment,forecast,ask = st.tabs(["Overview","Unit economics","Customers","Fee experiment","Forecast","Ask the data"])

with ops:
    a,b,c,e = st.columns([1.4,1,1.15,1.3])
    city = a.multiselect("Cities",cities,placeholder="All four cities")
    band = b.selectbox("Hour band",["Night","Day","Both"])
    arm = c.selectbox("Experiment group",list(ARMS))
    lo,hi = e.slider("Launch weeks",1,8,(1,8))
    x,users = select(city,band,lo,hi,ARMS[arm])
    t = x.sum(numeric_only=True)
    scope = f"{', '.join(city) or 'All cities'} · {band} · {arm} · Weeks {lo}–{hi}"
    buyers = users.buyers.sum()
    returning = users.repeaters.sum()
    kpis(("Delivered orders",indian(t.n),""),("Gross GMV",money(t.sales,0),""),
         ("Avg. order value",money(t.sales/t.n),""),("CM per order",money(t.cm/t.n),tone(t.cm)),
         ("Repeat rate",f"{100*returning/buyers:.2f}%",""),("On time",f"{100*t.ontime/t.n:.2f}%",""))
    note(f"Total contribution {money(t.cm,0)}   ·   Store costs {money(t.fixed,0)}   ·   Net GMV {money(t.sales-t.refunds,0)}   ·   Refunds {100*t.refunds/t.sales:.2f}% of GMV")
    left,right = st.columns(2)
    with left:
        with panel():
            title("Delivered orders by launch week")
            series = []
            for name,color,dash,symbol in [("Night",NIGHT,"solid","circle"),("Day",DAY,"dash","square")]:
                weekly = x[x.period==name].groupby("week").n.sum()
                if len(weekly):
                    series.append((name,weekly.to_list(),color,dash,symbol))
            line_chart(series,[f"W{i}" for i in range(lo,hi+1)],indian,band=="Both")
    with right:
        with panel():
            title("Contribution per order by city")
            g = summary(x,"city")
            cm = g["CM/order ₹"].sort_values()
            span = max(abs(cm).max(),1)
            labels = [money(v) for v in cm]
            fig = go.Figure(go.Bar(y=cm.index,x=cm,orientation="h",width=.46 if len(cm)>2 else .20,
                marker_color=[RED if v<0 else GREEN for v in cm],text=labels,
                textposition="outside",cliponaxis=False,textfont_color=INK,
                customdata=[indian(g.loc[k,"Orders"]) for k in cm.index],
                hovertemplate="%{y}<br>%{text} per order<br>%{customdata} deliveries<extra></extra>"))
            fig.update_xaxes(range=[min(0,cm.min())-.34*span*(cm.min()<0),max(0,cm.max())+.34*span*(cm.max()>=0)],tickprefix="₹")
            fig.update_yaxes(showgrid=False)
            chart(fig,left=86,right=42)
    title("City performance")
    operating_table(g,"City")
    note("CM = contribution margin. Overview filters also apply to Unit economics and the repeat analysis.")
    st.download_button("Download city totals",g.to_csv(),"zippto-cities.csv")
    with st.expander("Store performance and daily detail"):
        market = st.selectbox("Drill-down city",sorted(x.city.unique()))
        local = x[x.city==market]
        operating_table(summary(local,"store_id"),"Store")
        store = st.selectbox("Store",sorted(local.store_id.unique()))
        detail = summary(local[local.store_id==store],"dt")
        operating_table(detail,"Date")
        st.download_button("Download daily detail",detail.to_csv(),store+".csv")

with econ:
    note(scope)
    variable = (t.cm+t.fixed)/t.n
    kpis(("Net revenue / order",money(t.rev/t.n),""),("Before store costs",money(variable),tone(variable)),
         ("Store cost / order",money(t.fixed/t.n),""),("CM / order",money(t.cm/t.n),tone(t.cm)))
    with panel():
        title("How fees and fulfilment costs affect contribution per order")
        values = [.22*(t.sales-t.discounts)/t.n,t.fees/t.n,-t.riders/t.n,-t.packs/t.n,-t.fixed/t.n,t.cm/t.n]
        steps = ["Goods margin","Delivery fee","Rider","Packaging","Store cost","Contribution"]
        fig = go.Figure(go.Waterfall(orientation="h",y=steps,
            measure=["relative"]*5+["total"],x=values,width=.46,text=[money(v) for v in values],
            hovertemplate="%{y} · %{text}<extra></extra>",textposition="none",
            increasing_marker_color=GREEN,decreasing_marker_color=RED,totals_marker_color=GREEN if t.cm>=0 else RED))
        fig.update_yaxes(autorange="reversed",showgrid=False,tickvals=steps,
                         ticktext=[f"{step}   <b>{money(v)}</b>" for step,v in zip(steps,values)])
        fig.update_xaxes(tickprefix="₹",range=[min(0,values[-1])-5,max(sum(values[:2]),values[0])+8])
        chart(fig,310,left=160,right=12)
        note(f"Goods margin = 22% × ({money(t.sales/t.n)} average GMV − {money(t.discounts/t.n)} average discount). Refund credits reduce net GMV separately.")
    operating_table(summary(x,"period"),"Band")
    note("Each enabled store costs ₹2,300 per night, including idle nights. Group views allocate the charge by order count within each store-night before filtering.")

with people:
    note(scope)
    kpis(("Distinct buyers",indian(buyers),""),("One order",indian(buyers-returning),""),
         ("Repeat buyers",indian(returning),""),("Repeat rate",f"{100*returning/buyers:.2f}%",""))
    counts = users.groupby("city")[["buyers","repeaters"]].sum()
    counts["Repeat %"] = 100*counts.repeaters/counts.buyers
    counts = counts.sort_values("Repeat %")
    with panel():
        title("Share of buyers with at least two orders")
        fig = go.Figure(go.Bar(y=counts.index,x=counts["Repeat %"],orientation="h",width=.42,
            marker_color=DAY if band=="Day" else NIGHT,text=[f"{v:.2f}%" for v in counts["Repeat %"]],
            textposition="outside",textfont_color=INK,cliponaxis=False,
            customdata=[f"{indian(r.repeaters)} of {indian(r.buyers)} buyers" for r in counts.itertuples()],
            hovertemplate="%{y} · %{text}<br>%{customdata}<extra></extra>"))
        fig.update_xaxes(range=[0,100],ticksuffix="%",dtick=25)
        fig.update_yaxes(showgrid=False)
        chart(fig,75+40*len(counts),left=86,right=58)
    operating_table(counts.sort_values("Repeat %",ascending=False).rename(columns={"buyers":"Buyers","repeaters":"Repeat buyers"}),"City")
    title("Do night buyers place more daytime orders?")
    note("Full eight weeks, all assignments. The interval includes zero. Night buyers selected themselves, so the comparison cannot establish causality.")
    cohorts = read("day_cohorts")
    table(["Day orders per user","Night buyers","Other users","Difference","95% interval","p-value"],
        [[label,f"{v.night_buyers:.3f}",f"{v.others:.3f}",f"{v.effect:+.3f}",f"{v.low95:+.3f} to {v.high95:+.3f}",f"{v.p:.3f}"]
         for label,v in zip(["Since launch","Change from prior 8 weeks"],cohorts.itertuples())])

with experiment:
    note("All 42,000 assigned users, including non-buyers · Eight weeks · Free delivery minus control")
    effects = read("effects").set_index("metric")
    kpis(("Night order lift",f"{effects.loc['lift_pct','effect']:+.2f}%",""),
         ("Conversion change",f"{effects.loc['conversion_pct','effect']:+.3f} pp",""),
         ("AOV change",money(effects.loc["aov","effect"]),""),
         ("Variable CM / user",money(effects.loc["cm","effect"]),"loss"))
    title("Free delivery increased frequency but reduced contribution")
    table(["Assignment","Users","Night buyers","Orders","Orders / user","Variable CM / user"],
          [[r.arm.replace("_"," ").title(),indian(r.assigned),indian(r.buyers),indian(r.orders),
            f"{r.orders_per_user:.5f}",money(r.variable_cm_per_user)] for r in read("experiment").itertuples()])
    with panel():
        title("Additional night orders per assigned user by week")
        w = effects.loc[[f"week_{i}" for i in range(1,9)]]
        fig = go.Figure(go.Scatter(x=[f"W{i}" for i in range(1,9)],y=w.effect,mode="lines+markers",
            marker_size=7,line_color=NIGHT,error_y=dict(type="data",array=w.high95-w.effect,visible=True,color=NIGHT),
            customdata=w[["low95","high95"]].values,
            hovertemplate="%{x} · %{y:+.4f} orders<br>95% CI %{customdata[0]:+.4f} to %{customdata[1]:+.4f}<extra></extra>"))
        fig.add_hline(y=0,line_dash="dot",line_color=INK)
        chart(fig,215)
        note("Whiskers show pointwise 95% intervals. The advantage narrowed during weeks 5–8. Week 8 is consistent with zero. Shared capacity and changing demand limit conclusions about novelty.")
    title("Treatment effects and uncertainty")
    rows = []
    for idx,label in [("nights","Night orders / user"),("lift_pct","Relative lift"),("conversion_pct","Conversion"),
                      ("aov","Average order value"),("cm","Variable CM / user"),("variable_cm_per_order","Variable CM / order"),
                      ("weekly_change","Late vs early weekly change"),("prior","Prior day orders / user"),("daytime","Day orders / user")]:
        r = effects.loc[idx]
        def fmt(v,delta=False):
            if idx in ("cm","aov","variable_cm_per_order"):
                return money(v)
            if idx=="conversion_pct":
                return f"{v:.3f}"+(" pp" if delta else "%")
            if idx=="lift_pct":
                return f"{v:.2f}%"
            return f"{v:.5f}"
        p = "<0.0001" if str(r.p).startswith("<") or float(r.p)<.0001 else f"{float(r.p):.4f}"
        rows.append([label,fmt(r.free) if idx!="lift_pct" else "—",fmt(r.control) if idx!="lift_pct" else "—",
                     fmt(r.effect,True),f"{fmt(r.low95,True)} to {fmt(r.high95,True)}",p])
    table(["Metric","Free delivery","Control","Difference / lift","95% interval","p-value"],rows)
    balance = read("balance")
    note(f"Assignment checks · 50/50 split p = {balance.p.iloc[0]:.3f} · City mix p = {balance.p.iloc[1]:.3f}. Balance cannot prove randomisation.")
    note("Welch tests compare users. Per-order ratios use a user-level delta method. Lift uses a log ratio. pp = percentage points. Variable CM excludes shared fixed costs. Retain the fee and test targeted offers.")

with forecast:
    note("Night orders · All cities · Unchanged store coverage and fee mix")
    future = read("forecast")
    history = d[d.period=="Night"].groupby("week").n.sum()
    scores = read("backtest")
    kpis(("Last observed week",indian(history.iloc[-1]),""),("Weekly baseline",indian(future.orders.iloc[0]),""),
         ("Four-week demand",indian(future.orders.sum()),""),("Rolling error / week",indian(scores.rolling_mae.min()),""))
    with panel():
        title("Weekly night demand and four-week baseline")
        dates = pd.date_range("2026-09-28",periods=12,freq="7D")
        fig = go.Figure()
        for name,dateset,values,color,dash,symbol in [
            ("Observed",dates[:8],history.tolist(),NIGHT,"solid","circle"),
            ("Forecast",dates[7:],[history.iloc[-1],*future.orders],AMBER,"dash","diamond")]:
            fig.add_scatter(x=dateset,y=values,name=name,line=dict(color=color,dash=dash,width=2.4),
                mode="lines+markers",marker=dict(symbol=symbol,size=7),
                hovertemplate=name+" · %{x|%d %b}<br>%{y:,.0f} orders<extra></extra>")
        fig.update_xaxes(tickformat="%d %b",nticks=6)
        fig.update_yaxes(tickformat=",.0f")
        chart(fig,260,legend=True)
    left,right = st.columns(2)
    with left:
        title("Demand plan")
        table(["Week starting","Night orders"],[[pd.Timestamp(r.week_start).strftime("%d %b %Y"),indian(r.orders)] for r in future.itertuples()])
    with right:
        title("Forecast error in orders per week")
        table(["History","Rolling MAE","Holdout MAE","Prediction"],[[str(r.window)+" wk",f"{r.rolling_mae:.2f}",f"{r.holdout_mae:.2f}",indian(r.weekly_forecast,1)] for r in scores.itertuples()])
    note("MAE is mean absolute error. Carrying forward the last week performed best across four one-step checks. The only four-week holdout overlaps those checks. Reforecast after a fee or coverage change.")

def answer(question):
    """Constrained local parser. Reject unknown words instead of widening the scope."""
    q = question.lower().strip().strip("?.!")
    for alias,canonical in {"blr":"bengaluru","bangalore":"bengaluru","bombay":"mumbai",
                            "gurgaon":"gurugram","hyd":"hyderabad"}.items():
        q = re.sub(r"\b"+alias+r"\b",canonical,q)
    markets = [name for name in cities if re.search(r"\b"+name.lower()+r"\b",q)]
    periods = [p for p in ["Night","Day"] if re.search(r"\b"+p.lower()+r"\b",q)]
    groups = [g for g in ["Free delivery","Control"] if g.lower() in q]
    match = re.search(r"\bweeks?\s*(\d+)(?:\s*(?:-|–|to)\s*(\d+))?",q)
    start,end = (int(match[1]),int(match[2] or match[1])) if match else (1,8)
    if not 1<=start<=end<=8:
        return "Choose a week or an ascending range within weeks 1–8."
    measures = {"cm per order":"CM/order ₹","contribution per order":"CM/order ₹",
        "margin per order":"CM/order ₹","net gmv":"Net GMV ₹","gross gmv":"GMV ₹",
        "average order value":"AOV ₹","repeat rate":"Repeat %","on-time":"On time %",
        "on time":"On time %","refund rate":"Refund %","orders":"Orders","aov":"AOV ₹",
        "gmv":"GMV ₹","contribution":"CM ₹","cm":"CM ₹","repeat":"Repeat %"}
    remaining = q.replace(match[0]," ") if match else q
    selected = []
    for word,label in measures.items():
        remaining,count = re.subn(r"\b"+word+r"\b"," ",remaining)
        if count and label not in selected:
            selected.append(label)
    for term in markets+periods+groups:
        remaining = re.sub(r"\b"+term.lower()+r"\b"," ",remaining)
    remaining = re.sub(r"\b(show|me|what|is|the|how|many|were|in|for|and|vs|versus|compare|to|please|total|all|cities|of|during|rate)\b|[,?%]"," ",remaining)
    if remaining.strip() or not selected:
        return "I could not match that request. Try ‘Mumbai night orders’ or ‘Hyderabad vs Bengaluru repeat rate weeks 2–4’."
    lines = [f"Weeks {start}–{end} · IST"]
    for market in markets or [None]:
        for period in periods or ["Both"]:
            for group in groups or ["All groups"]:
                block,cohort = select([market] if market else [],period,start,end,ARMS[group])
                values = summary(block.assign(scope="Total"),"scope").iloc[0].to_dict()
                values["Repeat %"] = 100*cohort.repeaters.sum()/cohort.buyers.sum()
                lines.append(f"**{market or 'All cities'} · {period} · {group}**")
                lines.extend(f"{m.removesuffix(' ₹')} · {display(m,values[m])}" for m in selected)
    return "  \n".join(lines)

with ask:
    title("Query launch results")
    note("Local keyword search across all eight weeks. Specify filters in each question. Without filters, results include all cities, both bands and both groups.")
    examples = ["Mumbai night orders","Bangalore vs Hyderabad CM per order weeks 2–4","Free delivery vs control night repeat rate"]
    history = st.session_state.setdefault("history",[])
    def submit(q):
        history.extend([("user",q),("assistant",answer(q))])
    def send():
        submit(st.session_state.question)
    for col,q in zip(st.columns(3),examples):
        col.button(q,on_click=submit,args=(q,),width="stretch")
    st.chat_input("Ask about orders, GMV, CM or repeat rate",key="question",on_submit=send)
    if history:
        for i in reversed(range(max(0,len(history)-12),len(history),2)):
            with panel():
                st.text(history[i][1])
                st.markdown(history[i+1][1])
        st.button("Clear history",on_click=history.clear)
    else:
        table(["Field","Supported terms"],[
            ["Measures","Orders, GMV, net GMV, AOV, CM, CM per order"],
            ["Rates","Repeat rate, on time, refund rate"],
            ["City","Bengaluru, Mumbai, Hyderabad, Gurugram"],
            ["Period","Night, day, week 3, weeks 2–4"],
            ["Assignment","Free delivery, control"]])
        note("Use “vs” for comparisons. CM means contribution margin. The assistant reports aggregates and cannot infer causes.")
