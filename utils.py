from graphviz import Digraph
import streamlit as st
import time


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 1 — PRESET DATA
# ══════════════════════════════════════════════════════════════════════════════

regex_options = [
    "--- Select ---",
    "(aba+bab) (a+b)* (bab) (a+b)* (a+b+ab+ba) (a+b+aa)*",
    "((101 + 111 + 101) + (1+0+11)) (1 + 0 + 01)* (111 + 000 + 101) (1+0)*"
]

dfa_1 = {
    "states":      ["q1","q2","q3","q4","q5","q6","q7","q8","q9","q10","q11","T"],
    "alphabet":    ["a", "b"],
    "start_state": "q1",
    "end_states":  ["q10", "q11"],
    "transitions": {
        ("q1","a"): "q2",  ("q2","b"): "q3",  ("q3","a"): "q6",
        ("q1","b"): "q4",  ("q4","a"): "q5",  ("q5","b"): "q6",
        ("q2","a"): "T",   ("q3","b"): "T",   ("q4","b"): "T",   ("q5","a"): "T",
        ("T","a,b"): "T",
        ("q6","a"): "q6",  ("q6","b"): "q7",
        ("q7","b"): "q7",  ("q7","a"): "q8",
        ("q8","a"): "q6",  ("q8","b"): "q9",
        ("q9","a"): "q10", ("q9","b"): "q11",
        ("q10","a"): "q10",("q10","b"): "q11",
        ("q11","b"): "q11",("q11","a"): "q10",
    }
}

dfa_2 = {
    "states":      ["q1","q2","q3","q4","q5","q6","q7","q8"],
    "alphabet":    ["1", "0"],
    "start_state": "q1",
    "end_states":  ["q8"],
    "transitions": {
        ("q1","0,1"): "q2",
        ("q2","1"): "q3",  ("q2","0"): "q4",
        ("q3","0"): "q5",  ("q3","1"): "q6",
        ("q4","1"): "q3",  ("q4","0"): "q7",
        ("q5","1"): "q8",  ("q5","0"): "q7",
        ("q6","0"): "q5",  ("q6","1"): "q8",
        ("q7","1"): "q3",  ("q7","0"): "q8",
        ("q8","0,1"): "q8",
    }
}

cfg_1 = (
    "S  ->  W X bab X Y Z\n"
    "W  ->  aba  |  bab\n"
    "X  ->  aX  |  bX  |  lambda\n"
    "Y  ->  a  |  b  |  ab  |  ba\n"
    "Z  ->  aZ  |  bZ  |  aaZ  |  lambda"
)

cfg_2 = (
    "S  ->  W X Y Z\n"
    "W  ->  101  |  111  |  1  |  0  |  11\n"
    "X  ->  1X  |  0X  |  01X  |  lambda\n"
    "Y  ->  111  |  000  |  101\n"
    "Z  ->  1Z  |  0Z  |  lambda"
)

pda_1 = {
    "states": ["Start","Read1","Read2","Read3","Read4","Read5","Read6","Read7",
               "Read8","Read9","Read10","Read11","Read12","Read13","Accept1","Accept2"],
    "alphabet": ["a","b"], "start_state": "Start",
    "push_states": [None], "pop_states": [None],
    "accept_states": ["Accept1","Accept2"],
    "transitions": {
        ("Start",""):         "Read1",
        ("Read1","a"):        "Read2",   ("Read1","b"):        "Read3",
        ("Read2","b"):        "Read4",   ("Read3","a"):        "Read5",
        ("Read4","a"):        "Read6",   ("Read5","b"):        "Read6",
        ("Read6","b"):        "Read7",   ("Read6","a"):        "Read6",
        ("Read7","a"):        "Read8",   ("Read7","b"):        "Read7",
        ("Read8","b"):        "Read9",   ("Read8","a"):        "Read6",
        ("Read9","a"):        "Read10",  ("Read9","b"):        "Read11",
        ("Read10","b"):       "Read12",  ("Read10","a"):       "Read10",
        ("Read11","a"):       "Read13",  ("Read11","b"):       "Read11",
        ("Read10","^"):       "Accept1", ("Read11","^"):       "Accept1",
        ("Read12","a,b,^"):   "Accept2", ("Read13","a,b,^"):   "Accept2",
    }
}

pda_2 = {
    "states": ["Start","Read1","Read2","Read3","Read4","Read5","Read6","Read7","Read8","Accept"],
    "alphabet": ["1","0"], "start_state": "Start",
    "push_states": [None], "pop_states": [None],
    "accept_states": ["Accept"],
    "transitions": {
        ("Start",""):      "Read1",
        ("Read1","0,1"):   "Read2",
        ("Read2","0"):     "Read3",  ("Read2","1"):  "Read4",
        ("Read3","0"):     "Read5",  ("Read3","1"):  "Read4",
        ("Read4","0"):     "Read7",  ("Read4","1"):  "Read6",
        ("Read5","0"):     "Read8",  ("Read5","1"):  "Read4",
        ("Read6","0"):     "Read7",  ("Read6","1"):  "Read8",
        ("Read7","1"):     "Read8",  ("Read7","0"):  "Read3",
        ("Read8","0,1"):   "Read8",  ("Read8","^"):  "Accept",
    }
}


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 2 — DYNAMIC ENGINE  (Regex -> NFA -> DFA -> CFG -> PDA)
# ══════════════════════════════════════════════════════════════════════════════

class NFAState:
    """Single NFA state. transitions = list of (symbol, NFAState). '' = epsilon."""
    _id = 0
    def __init__(self):
        NFAState._id += 1
        self.id = f"n{NFAState._id}"
        self.transitions = []

    @classmethod
    def reset(cls):
        cls._id = 0


class NFAFragment:
    """A start + accept pair forming one NFA building block."""
    def __init__(self, start, accept):
        self.start  = start
        self.accept = accept


def regex_to_postfix(regex):
    """Shunting-Yard: infix regex -> postfix. Normalises + -> | and inserts . for concat."""
    PREC = {'*': 3, '.': 2, '|': 1}
    tokens = ['|' if c == '+' else c for c in regex if not c.isspace()]
    out = []
    for i, t in enumerate(tokens):
        out.append(t)
        if i + 1 < len(tokens):
            r = tokens[i + 1]
            if (t not in {'|', '('} or t in {'*', ')'}) and \
               (r not in {'|', '*', ')'} or r == '('):
                out.append('.')
    result, ops = [], []
    for tok in out:
        if tok not in PREC and tok not in ('(', ')'):
            result.append(tok)
        elif tok == '(':
            ops.append(tok)
        elif tok == ')':
            while ops and ops[-1] != '(':
                result.append(ops.pop())
            if ops: ops.pop()
        else:
            while ops and ops[-1] != '(' and PREC.get(ops[-1], 0) >= PREC[tok]:
                result.append(ops.pop())
            ops.append(tok)
    result.extend(reversed(ops))
    return result


def build_nfa(postfix):
    """Build NFA fragment from postfix token list."""
    NFAState.reset()
    stack = []
    for tok in postfix:
        if tok == '*':
            f = stack.pop()
            s0, s1 = NFAState(), NFAState()
            s0.transitions  += [('', f.start), ('', s1)]
            f.accept.transitions += [('', f.start), ('', s1)]
            stack.append(NFAFragment(s0, s1))
        elif tok == '|':
            f2, f1 = stack.pop(), stack.pop()
            s0, s1 = NFAState(), NFAState()
            s0.transitions += [('', f1.start), ('', f2.start)]
            f1.accept.transitions.append(('', s1))
            f2.accept.transitions.append(('', s1))
            stack.append(NFAFragment(s0, s1))
        elif tok == '.':
            f2, f1 = stack.pop(), stack.pop()
            f1.accept.transitions.append(('', f2.start))
            stack.append(NFAFragment(f1.start, f2.accept))
        else:
            s0, s1 = NFAState(), NFAState()
            s0.transitions.append((tok, s1))
            stack.append(NFAFragment(s0, s1))
    if not stack:
        s0, s1 = NFAState(), NFAState()
        s0.transitions.append(('', s1))
        return NFAFragment(s0, s1)
    return stack[0]


def all_nfa_states(frag):
    """BFS from start state — returns all NFA states in reachability order."""
    seen, queue, ordered = {frag.start}, [frag.start], []
    while queue:
        s = queue.pop(0)
        ordered.append(s)
        for _, t in s.transitions:
            if t not in seen:
                seen.add(t)
                queue.append(t)
    return ordered


def rename_nfa_bfs(frag):
    """
    FIX for shuffled state ordering bug:
    Thompson's Construction creates states in expression-evaluation order
    (inner fragments first), so the start state might be named n7 while
    n1/n2 are deep inside the NFA. This function renames all states in
    BFS order from the start — so n1 = start, n2/n3 = its neighbors, etc.
    This gives a clean sequential left-to-right visual layout.
    """
    states = all_nfa_states(frag)
    for i, s in enumerate(states):
        s.id = f"n{i + 1}"


def nfa_symbols(frag):
    """Return sorted list of non-epsilon symbols in the NFA."""
    return sorted({sym for s in all_nfa_states(frag)
                       for sym, _ in s.transitions if sym})


def _eclosure(states):
    """Epsilon-closure: all states reachable via epsilon-transitions."""
    closure, stack = set(states), list(states)
    while stack:
        for sym, t in stack.pop().transitions:
            if sym == '' and t not in closure:
                closure.add(t)
                stack.append(t)
    return frozenset(closure)


def _move(states, sym):
    """All states reachable by reading symbol sym from given states."""
    return {t for s in states for s2, t in s.transitions if s2 == sym}


def nfa_to_dfa(frag):
    """Convert NFA -> DFA via Subset Construction."""
    alphabet  = nfa_symbols(frag)
    start     = _eclosure([frag.start])
    name_map  = {start: "q1"}
    unmarked  = [start]
    trans     = {}
    ctr       = 1
    while unmarked:
        cur      = unmarked.pop(0)
        cur_name = name_map[cur]
        for sym in alphabet:
            nxt = _eclosure(_move(cur, sym))
            if not nxt:
                continue
            if nxt not in name_map:
                ctr += 1
                name_map[nxt] = f"q{ctr}"
                unmarked.append(nxt)
            trans[(cur_name, sym)] = name_map[nxt]
    ends = [n for ss, n in name_map.items() if frag.accept in ss]
    return {
        "states":      sorted(name_map.values(), key=lambda x: int(x[1:])),
        "alphabet":    alphabet,
        "start_state": "q1",
        "end_states":  sorted(ends, key=lambda x: int(x[1:])),
        "transitions": trans,
    }


def dfa_to_cfg(dfa):
    """Right-Linear Grammar from DFA."""
    pool = iter(c for c in 'ABCDEFGHIJKLMNOPQRUVWXYZ')
    nt = {}
    for s in dfa["states"]:
        if s == dfa["start_state"]: nt[s] = "S"
        elif s == "T":              nt[s] = "T"
        else:                       nt[s] = next(pool)
    prods = {v: [] for v in nt.values()}
    for (src, sym), dst in dfa["transitions"].items():
        prods[nt[src]].append(f"{sym}{nt[dst]}")
    for s in dfa["end_states"]:
        prods[nt[s]].append("lambda")
    S     = nt[dfa["start_state"]]
    lines = [f"S  ->  {' | '.join(prods[S])}"]
    lines += [f"{v}  ->  {' | '.join(p)}"
              for v, p in sorted(prods.items()) if v != S and p]
    return "\n".join(lines)


def dfa_to_pda(dfa):
    """Wrap DFA as a PDA."""
    t = {("Start", "e"): f"R_{dfa['start_state']}"}
    for (src, sym), dst in dfa["transitions"].items():
        t[(f"R_{src}", sym)] = f"R_{dst}"
    for s in dfa["end_states"]:
        t[(f"R_{s}", "e ")] = "Accept"
    return {
        "states":       ["Start"] + [f"R_{s}" for s in dfa["states"]] + ["Accept"],
        "alphabet":     dfa["alphabet"],
        "start_state":  "Start",
        "push_states":  [None], "pop_states": [None],
        "accept_states":["Accept"],
        "transitions":  t,
    }


def build_from_regex(regex_str):
    """Full pipeline: regex -> NFA -> DFA -> CFG -> PDA."""
    postfix = regex_to_postfix(regex_str)
    nfa     = build_nfa(postfix)
    rename_nfa_bfs(nfa)       # Fix shuffled state ordering
    dfa     = nfa_to_dfa(nfa)
    return {
        "nfa": nfa,
        "dfa": dfa,
        "cfg": dfa_to_cfg(dfa),
        "pda": dfa_to_pda(dfa),
    }


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 3 — TRANSITION TABLE
# ══════════════════════════════════════════════════════════════════════════════

def get_transition_table(dfa):
    """Returns { state_label : { symbol : next_state } }."""
    table = {}
    for state in dfa["states"]:
        label = state
        if state == dfa["start_state"]: label = "-> " + label
        if state in dfa["end_states"]:  label = label + " *"
        row = {}
        for sym in dfa["alphabet"]:
            dest = None
            for combo in ["0,1", "a,b"]:
                if (state, combo) in dfa["transitions"]:
                    dest = dfa["transitions"][(state, combo)]
                    break
            if dest is None:
                dest = dfa["transitions"].get((state, sym), "-")
            row[sym] = dest
        table[label] = row
    return table


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 4 — VISUALIZATION
# ══════════════════════════════════════════════════════════════════════════════

def _node_attrs(state, dfa):
    if state in dfa["end_states"]:
        return dict(shape="doublecircle", style="filled",
                    fillcolor="#A9DFBF", color="#1E8449", penwidth="2.5", fontname="Helvetica")
    elif state == "T":
        return dict(shape="circle", style="filled",
                    fillcolor="#F5B7B1", color="#C0392B", penwidth="1.5", fontname="Helvetica")
    else:
        return dict(shape="circle", style="filled",
                    fillcolor="#AED6F1", color="#2471A3", penwidth="1.5", fontname="Helvetica")


def generate_dfa_visualization(dfa):
    dot = Digraph(engine="dot", graph_attr={
        'rankdir': 'LR', 'bgcolor': 'transparent',
        'fontname': 'Helvetica', 'nodesep': '0.7', 'ranksep': '1.0',
    })
    dot.node('__s__', label='', shape='none', width='0', height='0')
    dot.edge('__s__', dfa['start_state'], arrowhead='vee', penwidth='2.0')
    for state in dfa["states"]:
        dot.node(state, **_node_attrs(state, dfa))
    for (src, sym), dst in dfa["transitions"].items():
        dot.edge(src, dst, label=f" {sym} ",
                 fontname="Helvetica", fontsize="11", arrowhead="vee")
    return dot


def generate_nfa_visualization(frag):
    """Draw NFA. After rename_nfa_bfs, n1=start giving clean sequential layout."""
    dot = Digraph(engine="dot", graph_attr={
        'rankdir': 'LR', 'bgcolor': 'transparent',
        'fontname': 'Helvetica', 'nodesep': '0.5', 'ranksep': '0.8',
    })
    states    = all_nfa_states(frag)
    accept_id = frag.accept.id
    dot.node('__ns__', label='', shape='none', width='0', height='0')
    dot.edge('__ns__', frag.start.id, arrowhead='vee', penwidth='2.0')
    for s in states:
        if s.id == accept_id:
            dot.node(s.id, shape="doublecircle", style="filled",
                     fillcolor="#A9DFBF", color="#1E8449", penwidth="2.5", fontname="Helvetica")
        else:
            dot.node(s.id, shape="circle", style="filled",
                     fillcolor="#AED6F1", color="#2471A3", penwidth="1.5", fontname="Helvetica")
    for s in states:
        for sym, tgt in s.transitions:
            dot.edge(s.id, tgt.id,
                     label=" e " if sym == '' else f" {sym} ",
                     fontname="Helvetica", fontsize="10", arrowhead="vee")
    return dot


def generate_pda_visualization(pda):
    dot = Digraph(engine="dot", graph_attr={
        'rankdir': 'LR', 'bgcolor': 'transparent', 'fontname': 'Helvetica',
    })
    dot.node('__ps__', label='', shape='none', width='0', height='0')
    dot.edge('__ps__', pda['start_state'], arrowhead='vee', penwidth='2.0')
    for state in pda["states"]:
        if state == pda["start_state"] or state in pda["accept_states"]:
            dot.node(state, shape="ellipse", style="filled",
                     fillcolor="#A9DFBF", color="#1E8449", penwidth="2", fontname="Helvetica")
        else:
            dot.node(state, shape="circle", style="filled",
                     fillcolor="#AED6F1", color="#2471A3", penwidth="1.5", fontname="Helvetica")
    for (src, sym), dst in pda["transitions"].items():
        dot.edge(src, dst, label=f" {sym} ",
                 fontname="Helvetica", fontsize="10", arrowhead="vee")
    return dot


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 5 — DFA VALIDATION & ANIMATION
# ══════════════════════════════════════════════════════════════════════════════

def validate_dfa(dfa, string):
    """Simulate DFA. Returns (accepted, state_checks)."""
    checks = []
    cur    = dfa["start_state"]
    for ch in string:
        for combo in ["0,1", "a,b"]:
            if (cur, combo) in dfa["transitions"]:
                ch = combo; break
        ok = (cur, ch) in dfa["transitions"]
        checks.append((cur, ok))
        if ok:
            cur = dfa["transitions"][(cur, ch)]
        else:
            return False, checks
    accept = cur in dfa["end_states"]
    checks.append((cur, accept))
    return accept, checks


def animate_dfa_validation(dfa, state_checks):
    """Step-by-step DFA animation."""
    dot   = generate_dfa_visualization(dfa)
    graph = st.graphviz_chart(dot.source, use_container_width=True)
    for state, ok in state_checks:
        time.sleep(1)
        shape = "doublecircle" if state in dfa["end_states"] else "circle"
        if ok and state in dfa["end_states"]:
            dot.node(state, shape=shape, style="filled",
                     fillcolor="#2ECC71", color="#1A7A44", penwidth="3", fontname="Helvetica")
        elif not ok:
            dot.node(state, shape=shape, style="filled",
                     fillcolor="#E74C3C", color="#922B21", penwidth="2", fontname="Helvetica")
        else:
            dot.node(state, shape=shape, style="filled",
                     fillcolor="#F7DC6F", color="#B7950B", penwidth="2", fontname="Helvetica")
            graph.graphviz_chart(dot.source, use_container_width=True)
            time.sleep(0.5)
            dot.node(state, **_node_attrs(state, dfa))
        graph.graphviz_chart(dot.source, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 6 — NFA VALIDATION & ANIMATION
# ══════════════════════════════════════════════════════════════════════════════

def validate_nfa(frag, string):
    """
    Validate string against NFA by tracking ALL simultaneously active states.

    Key difference from DFA:
      DFA  ->  exactly 1 active state at a time
      NFA  ->  a SET of states active at once (all possible paths)

    Algorithm:
      1. Start: epsilon-closure of start state
      2. Each character: move all active states + take epsilon-closure
      3. If accept state is in final active set -> ACCEPTED

    Returns:
      accepted : bool
      steps    : list of (char_read, frozenset of active state ids)
                 First entry = initial state with char='start'
    """
    current = set(_eclosure([frag.start]))
    steps   = [("start", frozenset(s.id for s in current))]

    for ch in string:
        moved   = _move(current, ch)
        current = set(_eclosure(moved)) if moved else set()
        steps.append((ch, frozenset(s.id for s in current)))
        if not current:
            break   # dead — no active states remaining

    accepted = frag.accept in current
    return accepted, steps


def animate_nfa_validation(frag, steps):
    """
    Animate NFA validation.
    All currently active states highlighted simultaneously (yellow while reading,
    green if accepted, red if rejected). Shows NFA exploring all paths at once.
    """
    accept_id  = frag.accept.id
    all_states = all_nfa_states(frag)

    dot   = generate_nfa_visualization(frag)
    graph = st.graphviz_chart(dot.source, use_container_width=True)

    for i, (char, active_ids) in enumerate(steps):
        time.sleep(1)
        is_last = (i == len(steps) - 1)

        # Reset all states to original colours
        for s in all_states:
            if s.id == accept_id:
                dot.node(s.id, shape="doublecircle", style="filled",
                         fillcolor="#A9DFBF", color="#1E8449", penwidth="2.5",
                         fontname="Helvetica")
            else:
                dot.node(s.id, shape="circle", style="filled",
                         fillcolor="#AED6F1", color="#2471A3", penwidth="1.5",
                         fontname="Helvetica")

        # Highlight active states
        for sid in active_ids:
            shape = "doublecircle" if sid == accept_id else "circle"
            if is_last:
                if accept_id in active_ids:
                    dot.node(sid, shape=shape, style="filled",
                             fillcolor="#2ECC71", color="#1A7A44",
                             penwidth="3", fontname="Helvetica")
                else:
                    dot.node(sid, shape=shape, style="filled",
                             fillcolor="#E74C3C", color="#922B21",
                             penwidth="2", fontname="Helvetica")
            else:
                dot.node(sid, shape=shape, style="filled",
                         fillcolor="#F7DC6F", color="#B7950B",
                         penwidth="2", fontname="Helvetica")

        graph.graphviz_chart(dot.source, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# SECTION 7 — PDA STACK SIMULATION (teacher-style with push/pop)
# ══════════════════════════════════════════════════════════════════════════════

def _fmt_stack(stack):
    """Format stack for display — top symbol on left."""
    return "  ".join(reversed(stack)) if stack else "empty (∅)"


def simulate_pda_stack(dfa, string):
    """
    Simulate the DFA as a proper PDA with visible stack operations.

    Stack design (matches what teacher teaches):
      - Stack starts with Z  (bottom of stack marker)
      - Each input symbol:   PUSH it onto the stack
      - End of input + state ∈ F:  POP all symbols one by one  →  ACCEPT
      - End of input + state ∉ F:  stack stays full            →  REJECT
      - Dead transition:            no transition exists        →  REJECT

    Returns:
      accepted : bool
      steps    : list of dicts  (one row per step for display table)
    """
    stack = ["Z"]
    state = dfa["start_state"]
    steps = []

    # ── Step 0: initial configuration ────────────────────────────────────────
    steps.append({
        "Step":            "0  (start)",
        "Symbol Read":     "—",
        "Current State":   state,
        "Stack  (top → bottom)": _fmt_stack(stack),
        "Operation":       "Initial  |  Push Z onto stack",
    })

    # ── Process each input symbol ─────────────────────────────────────────────
    for i, ch in enumerate(string, 1):
        c = ch
        for combo in ["0,1", "a,b"]:
            if (state, combo) in dfa["transitions"]:
                c = combo
                break

        if (state, c) in dfa["transitions"]:
            next_state = dfa["transitions"][(state, c)]
            stack.append(ch)          # ← PUSH input symbol
            state = next_state
            steps.append({
                "Step":            str(i),
                "Symbol Read":     ch,
                "Current State":   state,
                "Stack  (top → bottom)": _fmt_stack(stack),
                "Operation":       f"Push ( {ch} )  →  move to {state}",
            })
        else:
            # Dead configuration
            steps.append({
                "Step":            str(i),
                "Symbol Read":     ch,
                "Current State":   state,
                "Stack  (top → bottom)": _fmt_stack(stack),
                "Operation":       "No transition found  →  DEAD  ✖",
            })
            return False, steps

    # ── End of input ──────────────────────────────────────────────────────────
    accepted = state in dfa["end_states"]

    if accepted:
        steps.append({
            "Step":            "—",
            "Symbol Read":     "λ",
            "Current State":   f"{state}  ✓  (accept state)",
            "Stack  (top → bottom)": _fmt_stack(stack),
            "Operation":       f"All input read  |  {state} ∈ F  →  start POP",
        })
        # Pop every symbol one by one to show stack clearing
        while stack:
            popped = stack.pop()
            steps.append({
                "Step":            "—",
                "Symbol Read":     "λ",
                "Current State":   f"{state}  ✓",
                "Stack  (top → bottom)": _fmt_stack(stack),
                "Operation":       f"Pop ( {popped} )",
            })
        # Final accept row
        steps.append({
            "Step":            "—",
            "Symbol Read":     "λ",
            "Current State":   f"{state}  ✓",
            "Stack  (top → bottom)": "empty (∅)",
            "Operation":       "Stack empty + accept state  →  ACCEPTED  ✅",
        })
    else:
        steps.append({
            "Step":            "—",
            "Symbol Read":     "λ",
            "Current State":   f"{state}  ✗  (not accept state)",
            "Stack  (top → bottom)": _fmt_stack(stack),
            "Operation":       f"All input read  |  {state} ∉ F  →  REJECTED  ❌",
        })

    return accepted, steps