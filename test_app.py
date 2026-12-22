"""Exercise the Streamlit app against the v1.1 reference results."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

app = AppTest.from_file(str(Path(__file__).with_name("app.py")),default_timeout=40).run()
assert not app.exception
import re
def metrics():
    return re.findall(r'<strong class="[^"]*">([^<]+)</strong>', next(m.value for m in app.markdown if m.value.startswith('<div class="tiles"')))
assert metrics()==["29,343","₹1,39,40,154","₹475.08","−₹21.52","85.72%","80.31%"]
app.multiselect[0].select("Hyderabad").run()
assert metrics()[0]=="5,061" and metrics()[3]=="−₹52.14"
app.multiselect[0].unselect("Hyderabad").run()
for group,n in [("Control","13,589"),("Free delivery","15,754")]:
    app.selectbox[1].set_value(group).run()
    assert metrics()[0]==n
app.selectbox[1].set_value("All groups")
app.selectbox[0].set_value("Day").run()
assert metrics()[0]=="1,44,383"
app.selectbox[0].set_value("Both").run()
assert metrics()[0]=="1,73,726"
app.slider[0].set_range(2,4)
app.selectbox[1].set_value("Control")
app.multiselect[0].select("Mumbai").run()
assert not app.exception and app.selectbox[3].value.startswith("SMUM")
for q,expected in [("Mumbai night orders","8,973"),("Delhi night orders","could not match"),
                   ("Bangalore vs Hyderabad CM per order weeks 2–4","Bengaluru"),
                   ("Orders week 9","Choose a week"),("Free delivery vs control night repeat rate","Repeat %")]:
    app.chat_input[0].set_value(q).run()
    assert not app.exception and expected in app.session_state["history"][-1][1]
app.button[-1].click().run()
assert not app.session_state["history"]
next(b for b in app.button if b.label=="Mumbai night orders").click().run()
assert "8,973" in app.session_state["history"][-1][1]
print("PASS KPIs, city, hour band, group, range, drill-down and chat")
app.multiselect[0].unselect("Mumbai")
app.selectbox[1].set_value("All groups")
app.selectbox[0].set_value("Night")
app.slider[0].set_range(1,1).run()
assert not app.exception and metrics()[0]=="3,946"
app.slider[0].set_range(1,8)
app.selectbox[0].set_value("Day").run()
assert metrics()[3]=="₹97.17"
app.chat_input[0].set_value("Hyderabad night CM per order").run()
assert "−₹52.14" in app.session_state["history"][-1][1]
print("PASS single-week view, positive contribution and rupee formatting")
