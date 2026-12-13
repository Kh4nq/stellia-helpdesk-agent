"""Local Streamlit entry point. Widget actions are the only execution triggers."""
from base64 import b64encode
from dataclasses import asdict
from html import escape
from itertools import groupby
import json
from pathlib import Path

import streamlit as st

from helpdesk import tools
from helpdesk.agent import safe_query
from playground import runtime
from playground.responses import failure, render, vietnamese
from playground.scenarios import CASES, check

HERE = Path(__file__).parent
st.set_page_config(page_title="Stellia · Agent Playground", page_icon="✦", layout="wide")
st.html(HERE / "theme.css")
state = st.session_state
state.setdefault("page", "Playground")
state.setdefault("history", [])
state.setdefault("results", {})
state.setdefault("pending", None)
state.setdefault("draft", "")
state.setdefault("sequence", 0)
state.setdefault("language", "Auto")

EXAMPLES = [
    ("Booking status", "confirmation_number", "Kiểm tra đơn DEMO-01, số điện thoại 00001."),
    ("Ticket availability", "event_seat", "Any Lunar tickets left?"),
    ("Conditional lookup", "account_tree", "Hạng Star còn vé không? Nếu hết thì kiểm tra Lunar giúp tôi."),
    ("Refund request", "reply", "Tôi muốn hoàn lại vé Orbit đã mua."),
]


def navigate(page):
    state.page = page
    state.pending = None


def reset():
    state.history = []
    state.draft = ""
    state.pending = None
    state.pop("selected", None)


def preset(text):
    state.draft = text
    state.pending = None


def header():
    with st.container(key="navbar"):
        brand, nav, info = st.columns([1.1, 3.3, 1], vertical_alignment="center")
        brand.html('<div class="brand"><span>✦</span> Stellia</div>')
        with nav.container(horizontal=True, gap="small"):
            for title, icon in [("Playground", "forum"), ("Data Explorer", "database"),
                                ("Test Center", "science")]:
                st.button(title, key="nav_" + icon, icon=f":material/{icon}:",
                          type="primary" if state.page == title else "tertiary",
                          on_click=navigate, args=(title,))
        info.html('<div class="local"><i></i> Local session</div>')


def metrics(items):
    st.html('<div class="metrics">' + "".join(
        f'<div><small>{label}</small><strong>{escape(str(value))}</strong></div>'
        for label, value in items
    ) + '</div>')


def customer(result):
    text = render(result, state.language)
    if result.stop_reason == "completed":
        st.html('<div class="reply">' + "".join(
            f"<div>{escape(line)}</div>" for line in text.splitlines()
        ) + "</div>")
    elif result.stop_reason == "clarification":
        st.warning(text)
    elif result.stop_reason == "unsupported":
        st.info(text)
    else:
        st.error(text)


def trace(run):
    r = run.result
    badge = {"completed": "good", "unsupported": "info", "clarification": "ask"}.get(r.stop_reason, "bad")
    st.html(f'<div class="row"><span>{r.mode.title()} · {escape(run.model)}</span>'
            f'<b class="{badge}">{escape(r.stop_reason)}</b></div>')
    metrics([("Turns", f"{r.turns} / {run.budget}"), ("Tools", len(r.events)),
             ("Time", f"{run.milliseconds:.1f} ms")])
    st.progress(min(1.0, r.turns / run.budget))
    http = "unavailable" if r.mode == "real" else "0"
    st.caption(f"Classification attempts · {r.classification_attempts}   /   "
               f"Model invocations · {r.classification_attempts + r.turns}   /   HTTP requests · {http}")
    st.html('<div class="section">Structured output</div>')
    if r.classification:
        st.html('<div class="fields">' + "".join(
            f'<div><small>{key}</small><code>{escape(value) if value else "null"}</code></div>'
            for key, value in r.classification.items()
        ) + '</div>')
    else:
        st.caption("No validated classification.")
    st.html('<div class="section">Agent loop</div>')
    groups = {turn: list(events) for turn, events in groupby(r.events, key=lambda e: e["turn"])}
    for turn in range(1, r.turns + 1):
        calls = groups.get(turn, [])
        if calls:
            label = f"{len(calls)} calls in one batch" if len(calls) > 1 else "Tool call"
            items = []
            for event in calls:
                name = escape(event["tool"])
                args = escape(json.dumps(event["args"]))
                data = escape(json.dumps(event["observation"]))
                items.append(f'<code>{name}({args})</code><small>Observation</small><code>{data}</code>')
            st.html(f'<div class="turn"><b>Turn {turn} · {label}</b>{"".join(items)}</div>')
        else:
            st.caption(f"Turn {turn}  ·  No tool executed")
    st.html('<div class="section">Customer response</div>')
    customer(r)
    st.html('<div class="section">Original agent answer</div>')
    st.text(r.answer)
    with st.expander("Raw trace"):
        st.json(asdict(run))


def inspect_run():
    with st.container(border=True, key="inspector"):
        st.html('<div class="panel-title"><span>⌘</span> Agent Inspector</div>')
        if not state.history:
            metrics([("Turns", "—"), ("Tools", "—"), ("Time", "—")])
            st.html('<div class="section">Execution timeline</div>')
            for i, (name, desc) in enumerate([
                ("Classify", "Intent and extracted identifiers"),
                ("Decide", "Model reply or proposed tool calls"),
                ("Observe", "Validated arguments and tool results"),
                ("Finish", "Final answer and stop reason"),
            ], 1):
                kind = "step end" if i == 4 else "step"
                st.html(f'<div class="{kind}"><b>0{i}</b><div>{name}<small>{desc}</small></div></div>')
            st.caption("Waiting for your first run. No events recorded.")
            return
        history = state.history
        ids = list(reversed(range(len(history))))
        index = st.selectbox("Inspect run", ids, key="selected",
                             format_func=lambda i: f"Run {i+1:02} · {history[i].result.query[:55]}")
        run = history[index]
        st.text(run.result.query)
        trace(run)


def submit(question, budget, real):
    vi = vietnamese(question, state.language)
    with st.spinner("Đang kiểm tra yêu cầu…" if vi else "Checking your request…"):
        try:
            run = runtime.execute(question, budget, live_confirmed=real)
        except Exception:
            st.error(failure("configuration" if real else "tool_error", vi))
            return
    state.history.append(run)
    state.selected = len(state.history) - 1
    state.sequence += 1
    st.rerun()


def composer():
    if state.pending:
        question, budget = state.pending
        st.warning(f"Send this question to OpenRouter · {runtime.MODEL}? "
                   f"This run can use up to {budget + 2} paid requests.")
        st.text(safe_query(question))
        with st.container(horizontal=True):
            if st.button("Confirm one live run", type="primary", key=f"confirm_{state.sequence}"):
                state.pending = None
                state.sequence += 1
                submit(question, budget, True)
            if st.button("Cancel"):
                preset(question)
                st.rerun()
        return
    with st.container(key="examples", horizontal=True):
        for label, icon, question in EXAMPLES:
            st.button(label, icon=f":material/{icon}:", on_click=preset, args=(question,))
    with st.form("question_form", border=False):
        question = st.text_area("Customer question", key="draft", max_chars=600,
                                placeholder="Ask about a booking or ticket category…",
                                height=94, label_visibility="collapsed")
        msg, action = st.columns([1.9, 1], vertical_alignment="center")
        msg.caption("English or Vietnamese · Synthetic data only")
        send = action.form_submit_button("Review live run" if state.real else "Run agent",
                                         type="primary", icon=":material/play_arrow:", width="stretch")
    if send:
        if not question.strip() or safe_query(question) == "[masked]":
            st.warning("Enter a synthetic question without private identifiers or secrets.")
        elif state.real:
            if runtime.configured():
                state.pending = (question, state.budget)
                st.rerun()
            else:
                st.error(failure("configuration", vietnamese(question, state.language)))
        else:
            submit(question, state.budget, False)


def playground():
    st.title("Agent Playground")
    st.caption("Each question starts a new run. History stays in this session and is never sent as memory.")
    left, right = st.columns([1.6, 1], gap="medium")
    with left.container(border=True, key="studio"):
        mode, budget, clear = st.columns([2, 1.3, 1], vertical_alignment="bottom")
        mode.selectbox("Model mode", [False, True], format_func=lambda x: "Real · OpenRouter" if x else "Offline · Fake",
                       key="real", disabled=bool(state.pending))
        budget.number_input("Step budget", 1, 12, 6, key="budget", disabled=bool(state.pending))
        clear.button("Clear", icon=":material/restart_alt:", on_click=reset, width="stretch")
        state.language = st.radio("Reply language", ["Auto", "Vietnamese", "English"],
                                  index=["Auto", "Vietnamese", "English"].index(state.language),
                                  horizontal=True, key="reply_language")
        if state.real:
            if runtime.configured():
                st.caption(f"OpenRouter · {runtime.MODEL} · Confirmation required for every run")
            else:
                st.warning(f"Check OpenRouter configuration for {runtime.MODEL}. No calls sent.")
        if not state.history:
            art = b64encode((HERE / "orbit.svg").read_bytes()).decode("ascii")
            st.html(f'<div class="welcome"><img alt="" src="data:image/svg+xml;base64,{art}">'
                    '<h2>Ask Stellia</h2><p>Check a booking or explore ticket availability.</p></div>')
        else:
            with st.container(height=260, border=False, autoscroll=True):
                for number, run in enumerate(state.history, 1):
                    r = run.result
                    st.caption(f"Run {number:02}  /  {r.mode.title()}  /  {r.stop_reason}")
                    with st.chat_message("user", avatar=":material/person:"):
                        st.text(r.query)
                    with st.chat_message("assistant", avatar=":material/auto_awesome:"):
                        customer(r)
        composer()
    with right:
        inspect_run()


def explorer():
    st.title("Data Explorer")
    st.caption("Read-only synthetic fixtures · One concert at Stellia Arena")
    try:
        inventory = json.loads((tools.DATA_DIR / "inventory.json").read_text(encoding="utf8"))
        orders = json.loads((tools.DATA_DIR / "orders.json").read_text(encoding="utf8"))
    except (OSError, ValueError):
        st.error("Could not read the local JSON fixtures.")
        return
    for col, (alias, name) in zip(st.columns(3), tools.ALIASES.items()):
        n = inventory[name]
        col.html(f'<div class="ticket"><small>{escape(name.upper())}</small>'
                 f'<strong>{escape(alias.title())}</strong>'
                 f'<b class="{"good" if n else "bad"}">{int(n)} left{" · Sold out" if not n else ""}</b></div>')
    left, right = st.columns([1.5, 1], gap="medium")
    with left.container(border=True):
        st.subheader("Bookings")
        st.table(orders, hide_index=True)
    with right.container(border=True):
        st.subheader("Tool registry")
        for spec in tools.TOOL_DEFINITIONS:
            fn = spec["function"]
            st.code(fn["name"], language=None)
            st.write(fn["description"])
            with st.expander(f"{fn['name']} schema"):
                st.json(fn["parameters"])


def center():
    st.title("Test Center")
    st.caption("Deterministic offline checks · No API calls. The live model batched both categories in TC02.")
    main, side = st.columns([1.9, 1], gap="medium")
    with side.container(border=True):
        st.subheader("Regression suite")
        st.caption("Original Lab 1 tests · 90 second timeout")
        if st.button("Run pytest", icon=":material/terminal:", width="stretch"):
            with st.spinner("Running pytest…"):
                state.suite = runtime.regression()
        if "suite" in state:
            s = state.suite
            st.text(f"{s.status} · {s.seconds:.2f} s")
            st.text(" · ".join(f"{n} {k}" for k, n in s.counts.items()))
            st.code(s.output, language=None, wrap_lines=True)
    with main.container(border=True):
        title, action = st.columns([2, 1])
        title.subheader("Scenario tests")
        if action.button("Run all offline", type="primary", icon=":material/play_arrow:", width="stretch"):
            with st.spinner("Checking scenarios…"):
                state.results = {c.name: check(c) for c in CASES}
        summary = st.empty()
        for i, case in enumerate(CASES, 1):
            name, badge, button = st.columns([3, 1, 1], vertical_alignment="center")
            name.markdown(f"**{i:02}　{case.name}**")
            if button.button("Run", key=f"run_{i}", width="stretch"):
                state.results[case.name] = check(case)
            outcome = state.results.get(case.name)
            if outcome:
                badge.html(f'<b class="{"good" if outcome.status == "Pass" else "bad"}">{outcome.status}</b>')
            else:
                badge.caption("Ready")
            with st.expander("Details & trace"):
                st.caption("Scripted model" if case.script else "Offline fake model")
                st.text(case.question)
                st.write("Expected", case.expected)
                if outcome and outcome.run:
                    trace(outcome.run)
                elif outcome:
                    st.error(f"Scenario error after {outcome.milliseconds:.1f} ms.")
                else:
                    st.caption("Run this scenario to see its trace.")
        passed = sum(o.status == "Pass" for o in state.results.values())
        summary.caption(f"{passed} passed   ·   {len(state.results)} of {len(CASES)} checked")


header()
{"Playground": playground, "Data Explorer": explorer, "Test Center": center}[state.page]()
