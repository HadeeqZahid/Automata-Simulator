import streamlit as st
import utils
import pandas as pd

st.set_page_config(page_title="Automata Simulator", page_icon="🤖", layout="wide")

with st.sidebar:
    st.title("📖 TOA Reference")

    with st.expander("DFA — Formal Definition", expanded=True):
        st.markdown("""
**M = (Q, Σ, δ, q₀, F)**

| Symbol | Meaning |
|--------|---------|
| **Q**  | Finite set of states |
| **Σ**  | Input alphabets |
| **δ**  | Transition function: Q x Σ -> Q |
| **q₀** | Initial / start state |
| **F**  | Set of accepting states |

Arrow = start state  
Double circle = accept state (F)  
Green = accept, Red = trap (T), Blue = regular
""")

    with st.expander("String Accept / Reject"):
        st.markdown("""
**Accept:** All input scanned AND last state is in F

**Reject:** Dead transition found OR last state not in F
""")

    with st.expander("DFA vs NFA"):
        st.markdown("""
| | DFA | NFA |
|---|---|---|
| Dead config | Not allowed | Allowed |
| Multiple transitions | Not allowed | Allowed |
| e-moves (epsilon) | Not allowed | Allowed |
| Active states | Exactly 1 | A SET of states |

**DFA validation:** one state at a time  
**NFA validation:** ALL possible paths at once
""")

    with st.expander("NFA Validation Logic"):
        st.markdown("""
NFA tracks a **set** of active states simultaneously.

**Step by step:**
1. Start: epsilon-closure of start state
2. Each character: move all active states + epsilon-closure
3. End: if accept state is in active set -> ACCEPTED

**Key rule:** NFA accepts if ANY path leads to accept state.
""")

    with st.expander("Transition Table (delta)"):
        st.markdown("""
| State | a | b |
|-------|---|---|
| -> q0  | q1 | q2 |
| q1    | q1 | q2 |
| q2 *  | q1 | q2 |

**->** = start state  
**\\*** = accept state  
**-** = dead/trap
""")

    with st.expander("Regular Expression Syntax"):
        st.markdown("""
| Operator | Meaning |
|----------|---------|
| `a` | Symbol a |
| `a+b` | Union (a or b) |
| `ab` | Concatenation |
| `a*` | Kleene star (0 or more) |
| `lambda` | Empty string |

Example: `(a+b)*abb`
""")

    with st.expander("CFG — Context Free Grammar"):
        st.markdown("""
**G = (V, T, P, S)**

- V = Variables (CAPITALS)
- T = Terminals (alphabet)
- P = Production rules
- S = Start variable
""")

    with st.expander("PDA — Pushdown Automaton"):
        st.markdown("""
**PDA = FA + Stack (LIFO)**

Power: FA < PDA < Turing Machine
""")

    st.divider()
    st.caption("Built with Streamlit · Graphviz · Python")


st.title("🤖 Automata Simulator")
st.markdown("Build **NFA -> DFA** from any regular expression, validate strings on both, or explore preset examples.")
st.divider()

mode = st.radio("**Choose mode:**",
                ["✏️ Custom Regex Input", "📚 Preset Examples"],
                horizontal=True)


# ══════════════════════════════════════════════════════════════════════════════
# MODE 1 — CUSTOM REGEX INPUT
# ══════════════════════════════════════════════════════════════════════════════
if mode == "✏️ Custom Regex Input":
    st.subheader("Enter Your Regular Expression")
    st.markdown("Use `+` for union, `*` for Kleene star, `()` for grouping. Concatenation is implicit.")

    col_r, col_btn = st.columns([5, 1])
    with col_r:
        user_regex = st.text_input("Regex", value="(a+b)*abb",
                                   label_visibility="collapsed",
                                   placeholder="e.g. (a+b)*abb  or  (0+1)*00(0+1)*")
    with col_btn:
        build_btn = st.button("Build", use_container_width=True)

    if build_btn or user_regex:
        regex = user_regex.strip()
        if not regex:
            st.warning("Please enter a regular expression.")
            st.stop()

        with st.spinner("Building NFA and DFA..."):
            try:
                result = utils.build_from_regex(regex)
            except Exception as e:
                st.error(f"Error parsing regex: {e}")
                st.stop()

        nfa  = result["nfa"]
        dfa  = result["dfa"]
        cfg  = result["cfg"]
        pda  = result["pda"]
        alph = dfa["alphabet"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("DFA States",    len(dfa["states"]))
        c2.metric("Accept States", len(dfa["end_states"]))
        c3.metric("Alphabet",      f"{{{', '.join(alph)}}}")
        c4.metric("Start State",   dfa["start_state"])

        st.divider()

        t_nfa, t_dfa, t_table, t_cfg, t_pda = st.tabs([
            "NFA", "DFA Diagram", "Transition Table", "CFG", "PDA"
        ])

        with t_nfa:
            st.markdown("### Non-Deterministic Finite Automaton")
            st.info(
                "States numbered in BFS order: n1 = start, n2/n3 = neighbors, etc.  |  "
                "**e** = epsilon (empty transition)  |  "
                "NFA allows multiple paths and dead configurations.",
                icon="💡"
            )
            st.graphviz_chart(utils.generate_nfa_visualization(nfa), use_container_width=True)
            nfa_states = utils.all_nfa_states(nfa)
            st.markdown(
                f"**Total NFA states:** {len(nfa_states)}  |  "
                f"**Start:** {nfa.start.id}  |  "
                f"**Accept:** {nfa.accept.id}"
            )

        with t_dfa:
            st.markdown("### Deterministic Finite Automaton")
            st.info(
                "Converted from NFA using Subset Construction — "
                "each DFA state represents a set of NFA states.",
                icon="💡"
            )
            st.graphviz_chart(utils.generate_dfa_visualization(dfa), use_container_width=True)
            st.markdown(
                f"**Formal definition:** M = (Q, Σ, δ, {dfa['start_state']}, F)  \n"
                f"**Q** = {{ {', '.join(dfa['states'])} }}  \n"
                f"**Σ** = {{ {', '.join(alph)} }}  \n"
                f"**F** = {{ {', '.join(dfa['end_states'])} }}"
            )

        with t_table:
            st.markdown("### Transition Table (delta function)")
            st.info("-> = start state  |  * = accepting state  |  - = no transition", icon="💡")
            table_data = utils.get_transition_table(dfa)
            df = pd.DataFrame(table_data).T
            df.index.name   = "State"
            df.columns.name = "Input"

            def style_cell(v):
                if v == "-":               return "background-color:#FADBD8"
                if v in dfa["end_states"]: return "background-color:#D5F5E3"
                return ""

            st.dataframe(df.style.map(style_cell), use_container_width=True)
            st.caption("Red = dead/trap  |  Green = leads to accept state")

        with t_cfg:
            st.markdown("### Context-Free Grammar (CFG)")
            st.info("Each state -> non-terminal, each transition -> production rule.", icon="💡")
            st.code(cfg, language=None)

        with t_pda:
            st.markdown("### Pushdown Automaton (PDA)")
            st.info("PDA = FA + Stack. Regular language needs no real stack ops.", icon="💡")
            st.graphviz_chart(utils.generate_pda_visualization(pda), use_container_width=True)

        # ── String Validator — DFA + NFA ──────────────────────────────────────
        st.divider()
        st.subheader("🔍 String Validator")
        st.markdown(f"Validate a string over **{{{', '.join(alph)}}}** on both **DFA** and **NFA**.")

        col_s, col_v = st.columns([5, 1])
        with col_s:
            test_str = st.text_input("String", key="custom_str",
                                     label_visibility="collapsed",
                                     placeholder=f"e.g. {alph[0]}{alph[-1]}{alph[0]}")
        with col_v:
            val_btn = st.button("Validate", key="custom_val")

        if val_btn or test_str:
            s = test_str.replace(" ", "")
            if not s:
                st.error("Enter a string first.", icon="❌")
            elif not all(c in alph for c in s):
                bad = {c for c in s if c not in alph}
                st.error(f"Invalid characters: {bad} — allowed: {set(alph)}", icon="❌")
            else:
                st.write(f"**Input string:** `{s}`  |  **Length:** {len(s)}")

                # DFA Validation
                st.markdown("---")
                st.markdown("#### DFA Validation")
                st.caption("One active state at a time. Single deterministic path.")

                path, cur = [dfa["start_state"]], dfa["start_state"]
                for ch in s:
                    c = ch
                    for combo in ["0,1", "a,b"]:
                        if (cur, combo) in dfa["transitions"]: c = combo; break
                    if (cur, c) in dfa["transitions"]:
                        cur = dfa["transitions"][(cur, c)]; path.append(cur)
                    else:
                        path.append("DEAD"); break

                st.write("**State path:** " + "  ->  ".join(f"`{p}`" for p in path))
                dfa_accepted, dfa_checks = utils.validate_dfa(dfa, s)
                utils.animate_dfa_validation(dfa, dfa_checks)

                if dfa_accepted:
                    st.success(f"DFA: The string '{s}' is ACCEPTED.")
                else:
                    st.error(f"DFA: The string '{s}' is REJECTED.")

                # NFA Validation
                st.markdown("---")
                st.markdown("#### NFA Validation")
                st.caption("A SET of states is active at each step. NFA explores all paths simultaneously.")

                nfa_accepted, nfa_steps = utils.validate_nfa(nfa, s)

                rows = []
                for i, (char, ids) in enumerate(nfa_steps):
                    action = "Initial (e-closure of start)" if i == 0 else f"Read '{char}'"
                    active = "{ " + ", ".join(sorted(ids)) + " }" if ids else "empty — DEAD"
                    rows.append({"Step": i, "Action": action, "Active NFA States": active})

                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                st.write(f"**Accept state:** `{nfa.accept.id}`  |  "
                         f"**Reachable at end:** {'Yes' if nfa_accepted else 'No'}")

                utils.animate_nfa_validation(nfa, nfa_steps)

                if nfa_accepted:
                    st.success(f"NFA: The string '{s}' is ACCEPTED.")
                else:
                    st.error(f"NFA: The string '{s}' is REJECTED.")

                # PDA Stack Simulation
                st.markdown("---")
                st.markdown("#### PDA Simulation (Stack Operations)")
                st.caption(
                    "PDA = FA + Stack (LIFO).  "
                    "Each symbol read → PUSH onto stack.  "
                    "At accept state → POP all.  "
                    "Stack starts with Z (bottom marker)."
                )

                pda_ok, pda_steps = utils.simulate_pda_stack(dfa, s)
                df_pda = pd.DataFrame(pda_steps)

                def style_pda_row(v):
                    v = str(v)
                    if "ACCEPTED" in v:   return "background-color:#D5F5E3; font-weight:bold"
                    if "REJECTED" in v or "DEAD" in v: return "background-color:#FADBD8; font-weight:bold"
                    if "Push" in v:       return "background-color:#EBF5FB"
                    if "Pop" in v:        return "background-color:#FEF9E7"
                    if "start POP" in v:  return "background-color:#FEF9E7; font-weight:bold"
                    return ""

                st.dataframe(
                    df_pda.style.map(style_pda_row, subset=["Operation"]),
                    use_container_width=True,
                    hide_index=True,
                )
                if pda_ok:
                    st.success(f"PDA: '{s}' ACCEPTED — stack emptied, accept state reached.")
                else:
                    st.error(f"PDA: '{s}' REJECTED.")

                # Summary
                st.markdown("---")
                col_d, col_n, col_p = st.columns(3)
                with col_d:
                    if dfa_accepted:
                        st.success("DFA: ACCEPTED")
                    else:
                        st.error("DFA: REJECTED")
                with col_n:
                    if nfa_accepted:
                        st.success("NFA: ACCEPTED")
                    else:
                        st.error("NFA: REJECTED")
                with col_p:
                    if pda_ok:
                        st.success("PDA: ACCEPTED")
                    else:
                        st.error("PDA: REJECTED")

                if dfa_accepted == nfa_accepted == pda_ok:
                    st.info("All three give the same result — DFA, NFA and PDA accept the same language.", icon="✅")


# ══════════════════════════════════════════════════════════════════════════════
# MODE 2 — PRESET EXAMPLES
# ══════════════════════════════════════════════════════════════════════════════
else:
    PRESETS = {
        utils.regex_options[1]: (utils.dfa_1, utils.cfg_1, utils.pda_1),
        utils.regex_options[2]: (utils.dfa_2, utils.cfg_2, utils.pda_2),
    }
    SAMPLES = {
        utils.regex_options[1]: "abaababbab",
        utils.regex_options[2]: "101110001",
    }

    def on_change():
        sel = st.session_state.regex_sel
        st.session_state.preset_disabled = (sel == "--- Select ---")
        st.session_state.preset_str = ""

    for k, v in [("preset_disabled", True), ("preset_str", "")]:
        if k not in st.session_state:
            st.session_state[k] = v

    st.subheader("Course-Assigned Regular Expressions")
    st.markdown("""
1. `(aba+bab) (a+b)* (bab) (a+b)* (a+b+ab+ba) (a+b+aa)*`
2. `((101 + 111 + 101) + (1+0+11)) (1 + 0 + 01)* (111 + 000 + 101) (1+0)*`
""")

    regex_sel = st.selectbox("**Select a Regular Expression:**",
                              options=utils.regex_options,
                              key="regex_sel", on_change=on_change)

    if regex_sel in PRESETS:
        dfa, cfg, pda = PRESETS[regex_sel]
        alph = dfa["alphabet"]

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total States",  len(dfa["states"]))
        c2.metric("Accept States", len(dfa["end_states"]))
        c3.metric("Alphabet",      f"{{{', '.join(alph)}}}")
        c4.metric("Start State",   dfa["start_state"])

        st.divider()

        t_dfa, t_table, t_cfg, t_pda = st.tabs([
            "DFA Diagram", "Transition Table", "CFG", "PDA"
        ])

        with t_dfa:
            st.markdown("### Deterministic Finite Automaton")
            st.info("Arrow = Start  |  Green double circle = Accept (F)  |  Red = Trap (T)", icon="💡")
            st.graphviz_chart(utils.generate_dfa_visualization(dfa), use_container_width=True)
            st.markdown(
                f"**M = (Q, Σ, δ, {dfa['start_state']}, F)**  \n"
                f"Q = {{ {', '.join(dfa['states'])} }}  \n"
                f"Σ = {{ {', '.join(alph)} }}  \n"
                f"F = {{ {', '.join(dfa['end_states'])} }}"
            )

        with t_table:
            st.markdown("### Transition Table (delta function)")
            st.info("-> = start  |  * = accept  |  - = no transition", icon="💡")
            table_data = utils.get_transition_table(dfa)
            df_t = pd.DataFrame(table_data).T
            df_t.index.name = "State"
            df_t.columns.name = "Input"

            def style_preset(v):
                if v in ["T", "-"]:        return "background-color:#FADBD8"
                if v in dfa["end_states"]: return "background-color:#D5F5E3"
                return ""

            st.dataframe(df_t.style.map(style_preset), use_container_width=True)
            st.caption("Red = leads to trap  |  Green = leads to accept state")

        with t_cfg:
            st.markdown("### Context-Free Grammar (CFG)")
            st.code(cfg, language=None)

        with t_pda:
            st.markdown("### Pushdown Automaton (PDA)")
            st.graphviz_chart(utils.generate_pda_visualization(pda), use_container_width=True)

        st.divider()
        st.subheader("🔍 String Validator")

        col_s, col_v = st.columns([5, 1])
        with col_s:
            preset_str = st.text_input("String", key="preset_str",
                                       label_visibility="collapsed",
                                       placeholder=SAMPLES.get(regex_sel, f"e.g. {alph[0]}{alph[-1]}"))
        with col_v:
            val_btn = st.button("Validate", key="preset_val")

        if val_btn or preset_str:
            s = preset_str.replace(" ", "")
            if not s:
                st.error("Enter a string first.", icon="❌")
            elif not all(c in alph for c in s):
                bad = {c for c in s if c not in alph}
                st.error(f"Invalid characters: {bad} — allowed: {set(alph)}", icon="❌")
            else:
                path, cur = [dfa["start_state"]], dfa["start_state"]
                for ch in s:
                    for combo in ["0,1", "a,b"]:
                        if (cur, combo) in dfa["transitions"]: ch = combo; break
                    if (cur, ch) in dfa["transitions"]:
                        cur = dfa["transitions"][(cur, ch)]; path.append(cur)
                    else:
                        path.append("DEAD"); break

                st.write(f"**Input:** `{s}`  |  **Length:** {len(s)}")
                st.write("**State path:** " + "  ->  ".join(f"`{p}`" for p in path))

                accepted, checks = utils.validate_dfa(dfa, s)
                utils.animate_dfa_validation(dfa, checks)

                if accepted:
                    st.success(f"DFA: The string '{s}' is ACCEPTED.")
                else:
                    st.error(f"DFA: The string '{s}' is REJECTED.")

                # PDA Stack Simulation
                st.markdown("---")
                st.markdown("#### PDA Simulation (Stack Operations)")
                st.caption(
                    "PDA = FA + Stack (LIFO).  "
                    "Each symbol read → PUSH.  "
                    "At accept state → POP all.  "
                    "Z = bottom of stack marker."
                )

                pda_ok, pda_steps = utils.simulate_pda_stack(dfa, s)
                df_pda = pd.DataFrame(pda_steps)

                def style_pda_preset(v):
                    v = str(v)
                    if "ACCEPTED" in v:   return "background-color:#D5F5E3; font-weight:bold"
                    if "REJECTED" in v or "DEAD" in v: return "background-color:#FADBD8; font-weight:bold"
                    if "Push" in v:       return "background-color:#EBF5FB"
                    if "Pop" in v:        return "background-color:#FEF9E7"
                    if "start POP" in v:  return "background-color:#FEF9E7; font-weight:bold"
                    return ""

                st.dataframe(
                    df_pda.style.map(style_pda_preset, subset=["Operation"]),
                    use_container_width=True,
                    hide_index=True,
                )
                if pda_ok:
                    st.success(f"PDA: '{s}' ACCEPTED — stack emptied, accept state reached.")
                else:
                    st.error(f"PDA: '{s}' REJECTED.")

    else:
        st.info("Select a regular expression from the dropdown above to begin.", icon="💡")