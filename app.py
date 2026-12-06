from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import pandas as pd
import streamlit as st

from trustchain.data_gen import demo_cases, generate
from trustchain.engine import THRESHOLD
from trustchain.feedback import record_outcome
from trustchain.model import RiskModel
from trustchain.story import make_engine, run_story

DATA_DIR = Path(__file__).parent / "data" / "ui"
COLORS = {"APPROVE": "#1f9d55", "REJECT": "#d64545", "ESCALATE": "#d99a1c"}
BG, FG = "#0e1117", "#e6e8ee"


@st.cache_resource
def load_model():
    return RiskModel()


@st.cache_data
def load_cases():
    return {c["case_id"]: c for c in demo_cases() + generate()}


def reset(fresh=True):
    st.session_state.engine = make_engine(DATA_DIR, fresh=fresh, model=load_model())
    st.session_state.traces = {}  # case_id -> latest trace dict
    st.session_state.results = {}  # trace_id -> outcome result
    st.session_state.story = None
    st.session_state.verify = None


def demo_story():
    reset()
    first, result, second = run_story(st.session_state.engine)
    st.session_state.traces = {t.case_id: t.to_dict() for t in (first, second)}
    st.session_state.results = {first.trace_id: result}
    st.session_state.story = (
        f"1. {first.case_id}: {first.decision.outcome} with a flagged income conflict\n"
        f"2. Outcome: {result['actual']}\n"
        f"3. Attribution: {result['label']}, blaming {', '.join(result['blamed_sources'])}\n"
        + "".join(f"4. {s} reliability {result['before'][s]:.3f} → {result['after'][s]:.3f}\n"
                  for s in result["blamed_sources"])
        + f"5. Similar case {second.case_id}: {second.decision.outcome}")
    st.session_state.case_id = first.case_id
    st.session_state.outcome_trace = first.trace_id


def decide():
    trace = st.session_state.engine.decide(load_cases()[st.session_state.case_id])
    st.session_state.traces[trace.case_id] = trace.to_dict()
    st.session_state.verify = None


def verify():
    st.session_state.verify = st.session_state.engine.ledger.verify_chain()


def tamper():
    st.session_state.engine.ledger.tamper(st.session_state.tamper_index)
    st.session_state.verify = None


def draw_graph(trace):
    g = st.session_state.engine.graph(trace)
    kinds = nx.get_node_attributes(g, "kind")
    pos = {}
    for kind, x in (("evidence", 0.0), ("decision", 1.0), ("policy", 1.7)):
        nodes = sorted((n for n in g if kinds[n] == kind),
                       key=lambda n: (g.nodes[n].get("field", ""), g.nodes[n].get("source", ""), n))
        for i, n in enumerate(nodes):
            pos[n] = (x, 0.5 - (i + 0.5) / len(nodes))
    labels = {n: f"{d['field']} · {d['source'].split('_')[0]}: {d['value']:g}" if d["kind"] == "evidence"
              else n.split(":", 1)[1] for n, d in g.nodes(data=True)}

    fig, ax = plt.subplots(figsize=(10, 6), facecolor=BG)
    node_color = {"evidence": "#4f8cff", "policy": "#9b7bd4",
                  "decision": COLORS[trace["decision"]["outcome"]]}
    nx.draw_networkx_nodes(g, pos, ax=ax, node_color=[node_color[kinds[n]] for n in g],
                           node_size=[900 if kinds[n] != "evidence" else 140 for n in g])
    for rel, color, width, curve in (("supports", "#4a5265", 1, 0), ("derived_from", "#9b7bd4", 1.5, 0),
                                     ("contradicts", "#ff4b4b", 2.5, -0.6)):
        edges = [(a, b) for a, b, d in g.edges(data=True) if d["rel"] == rel]
        if edges:
            nx.draw_networkx_edges(g, pos, ax=ax, edgelist=edges, edge_color=color, width=width,
                                   arrows=True, arrowstyle="-" if rel == "contradicts" else "-|>",
                                   connectionstyle=f"arc3,rad={curve}",
                                   node_size=140 if rel == "contradicts" else 900)
    for n, (x, y) in pos.items():
        evidence = kinds[n] == "evidence"
        ax.text(x - 0.05 if evidence else x, y if evidence else y - 0.07, labels[n], color=FG,
                fontsize=8, ha="right" if evidence else "center", va="center")
    ax.set_xlim(-0.8, 2.0)
    ax.set_ylim(-0.6, 0.55)
    ax.axis("off")
    st.pyplot(fig)
    plt.close(fig)


def console():
    cases = load_cases()
    st.selectbox("Case", list(cases), key="case_id")
    st.button("Decide", type="primary", on_click=decide)
    trace = st.session_state.traces.get(st.session_state.case_id)
    if not trace:
        st.info("Press Decide to evaluate this case.")
        return
    d = trace["decision"]
    st.markdown(f"<div style='background:{COLORS[d['outcome']]};color:white;font-size:2.4rem;font-weight:700;"
                f"text-align:center;border-radius:12px;padding:0.6rem'>{d['outcome']}</div>",
                unsafe_allow_html=True)
    st.progress(min(1.0, d["confidence"]), text=f"Confidence {d['confidence']:.3f} (threshold {THRESHOLD})")
    b = d["breakdown"]
    factors = [("Model probability", b["model_prob"]), ("Avg source reliability", b["avg_source_reliability"]),
               ("Conflict penalty", b["conflict_penalty"]), ("Missing penalty", b["missing_penalty"])]
    for col, (name, value) in zip(st.columns(4), factors):
        col.metric(name, f"{value:.3f}")
    st.caption(f"confidence = model prob × reliability × (1 − conflict) × (1 − missing) · "
               f"P(repay) = {d['p_repay']:.3f}")

    for c in trace["conflicts"]:
        values = ", ".join(f"{s}: {v:,}" for s, v in c["values"].items())
        state = "resolved" if c["resolved"] else "UNRESOLVED"
        st.warning(f"**Conflict on {c['field']}** ({c['spread']:.0%} spread, {state}). {values}", icon="⚠️")
    for f in trace["missing"]:
        st.warning(f"**Missing field:** {f}", icon="❓")
    for veto in d["vetoes"]:
        st.error(f"**Policy veto:** {veto}")

    st.subheader("Evidence")
    st.dataframe(pd.DataFrame([{"field": e["field"], "value": e["value"], "source": e["source"],
                                "reliability": round(trace["reliability"][e["source"]], 3)}
                               for e in trace["evidence"]]), hide_index=True, width="stretch")
    st.subheader("Reasoning path")
    st.markdown("\n".join(f"{i}. {s}" for i, s in enumerate(trace["steps"], 1)))
    st.subheader("Evidence graph")
    st.caption("Red = contradicts · grey = supports · purple = derived from policy")
    draw_graph(trace)
    with st.expander("Raw trace JSON"):
        st.json(trace)


def audit():
    records = st.session_state.engine.ledger.records()
    if not records:
        st.info("The ledger is empty. Decide a case or run the demo story.")
        return
    st.dataframe(pd.DataFrame([{"#": i, "trace_id": r["trace_id"], "case": r["case_id"],
                                "decision": r["decision"]["outcome"],
                                "confidence": round(r["decision"]["confidence"], 3),
                                "prev_hash": r["prev_hash"][:16], "hash": r["hash"][:16]}
                               for i, r in enumerate(records)]), hide_index=True, width="stretch")
    st.button("Verify chain", on_click=verify)
    if st.session_state.verify:
        ok, bad = st.session_state.verify
        if ok:
            st.success("Chain verified: every hash matches.")
        else:
            st.error(f"Verification FAILED at record #{bad}: contents do not match the hash chain.")
    st.selectbox("Record to tamper", range(len(records)), key="tamper_index")
    st.button("Tamper with record", on_click=tamper)


def outcomes():
    engine = st.session_state.engine
    records = {r["trace_id"]: r for r in engine.ledger.records()
               if r["decision"]["outcome"] != "ESCALATE" or r["trace_id"] in st.session_state.results}
    if not records:
        st.info("No approved or rejected cases yet. Escalated cases have no prediction to score.")
        return
    trace_id = st.selectbox("Decided case", list(records), key="outcome_trace",
                            format_func=lambda t: f"{records[t]['case_id']} · "
                                                  f"{records[t]['decision']['outcome']} · {t}")
    actual = st.radio("Actual outcome", ["DEFAULT", "REPAID"], horizontal=True)
    done = trace_id in st.session_state.results
    if st.button("Simulate outcome", type="primary", disabled=done):
        try:
            st.session_state.results[trace_id] = record_outcome(engine, trace_id, actual)
            st.rerun()
        except ValueError as err:
            st.error(str(err))
    result = st.session_state.results.get(trace_id)
    if not result:
        return
    left, right = st.columns(2)
    left.metric("Predicted", result["predicted"] or "none")
    right.metric("Actual", result["actual"])
    show = st.success if result["label"] == "correct" else st.warning
    show(f"**{result['label']}**: {result['explanation']}")
    if result["blamed_sources"]:
        st.markdown(f"Blamed: **{', '.join(result['blamed_sources'])}**")
    for f in result["flips"]:
        st.markdown(f"- Without `{f['source']}.{f['field']}` the decision becomes **{f['new_decision']}**")

    chart = pd.DataFrame({"before": result["before"], "after": result["after"]})
    fig, ax = plt.subplots(figsize=(8, 3.5), facecolor=BG)
    ax.set_facecolor(BG)
    chart.plot.bar(ax=ax, color=["#6b7280", "#4f8cff"], rot=0)
    ax.set_ylim(0, 1)
    ax.set_ylabel("reliability", color=FG)
    ax.tick_params(colors=FG)
    for spine in ax.spines.values():
        spine.set_color("#4a5265")
    ax.legend(facecolor=BG, labelcolor=FG)
    st.pyplot(fig)
    plt.close(fig)


st.set_page_config(page_title="TrustChain AI", page_icon="🔗", layout="wide")
if "engine" not in st.session_state:
    reset(fresh=False)

with st.sidebar:
    st.header("TrustChain AI")
    st.button("Run demo story", type="primary", on_click=demo_story)
    st.button("Reset", on_click=reset)
    st.caption("Both buttons clear the app's ledger and learned reliability.")
    if st.session_state.story:
        st.markdown(st.session_state.story)
        st.caption("Pick DEMO-B in the case selector to see the follow-up decision.")

st.title("Self-auditing loan decisions")
for tab, render in zip(st.tabs(["Decision Console", "Audit Ledger", "Outcomes & Learning"]),
                       (console, audit, outcomes)):
    with tab:
        render()
