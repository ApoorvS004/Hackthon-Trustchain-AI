import networkx as nx


def build_graph(trace):
    """Evidence graph from a trace dict. Nodes have `kind`, edges have `rel`."""
    g = nx.DiGraph()
    decision = f"decision:{trace['decision']['outcome']}"
    g.add_node(decision, kind="decision")
    for e in trace["evidence"]:
        g.add_node(e["id"], kind="evidence", field=e["field"], source=e["source"], value=e["value"])
        g.add_edge(e["id"], decision, rel="supports")
    for c in trace["conflicts"]:
        items = [e for e in trace["evidence"] if e["field"] == c["field"]]
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                if abs(a["value"] - b["value"]) / max(abs(a["value"]), abs(b["value"]), 1e-9) > 0.10:
                    g.add_edge(a["id"], b["id"], rel="contradicts")
    for veto in trace["decision"]["vetoes"] or ["hard rules: passed"]:
        node = f"policy:{veto.split(':')[0]}"
        g.add_node(node, kind="policy")
        g.add_edge(decision, node, rel="derived_from")
    return g
