"""Interface Streamlit : choix du niveau 0-3, sources citées, coûts, trace complète, confirmation des actions.
Lancer :  streamlit run app.py
"""
import json
import time
from pathlib import Path

import streamlit as st

from foodassistant import config
from foodassistant.pipeline import FoodAssistant
from foodassistant.tracing import Trace

st.set_page_config(page_title="Food Assistant", page_icon="🍳", layout="wide")


@st.cache_resource(show_spinner="Chargement du corpus et des index…")
def load():
    return FoodAssistant()


fa = load()
S = st.session_state
S.setdefault("history", [])
S.setdefault("pending", None)
S.setdefault("out_dir", str(config.OUTPUTS_DIR / f"session_{int(time.time())}"))

# ------------------------------------------------------------------ barre latérale
with st.sidebar:
    st.title("🍳 Food Assistant")
    level = st.radio("Niveau", [0, 1, 2, 3], index=2, format_func=lambda l: f"{l} · {config.LEVEL_NAMES[l]}",
                     help="0 : LLM seul · 1 : RAG (sources citées, abstention) · 2 : agent + outils · 3 : agent + recherche hybride BM25/dense")
    st.caption({0: "Aucun document, aucun outil : la référence à battre.", 1: "Recherche dense, citations, abstention si rien de pertinent.",
                2: "6 outils, boucle bornée, confirmation avant toute action.", 3: "Niveau 2 avec recherche hybride (extension mesurée contre le niveau 2)."}[level])
    pantry = st.text_input("Garde-manger (séparés par des virgules)", "")
    allergies = st.multiselect("Allergies", ["gluten", "lait", "oeufs", "poisson", "moutarde", "fruits à coque"])
    st.divider()
    st.caption(f"LLM : `{fa.llm.name}`  \nEmbeddings : `{fa.embedder.name}`  \nCorpus : `{fa.kb.corpus_dir.name}` ({len(fa.kb.recipes)} recettes, {len(fa.kb.foods)} fiches)")
    if st.button("Nouvelle conversation"):
        S.history, S.pending = [], None
        S.out_dir = str(config.OUTPUTS_DIR / f"session_{int(time.time())}")
        st.rerun()


def make_env():
    return fa.new_env(S.out_dir, [p.strip() for p in pantry.split(",") if p.strip()], allergies, level)


def show(ans, container):
    with container:
        st.markdown(ans.text)
        if ans.citations:
            st.caption("Sources : " + " · ".join(f"`{c}`" for c in ans.citations))
        c = st.columns(5)
        c[0].metric("Tokens", ans.tokens_in + ans.tokens_out)
        c[1].metric("Latence", f"{ans.latency_s:.1f} s")
        c[2].metric("Étapes LLM", ans.steps)
        if fa.s.price_in_per_m or fa.s.price_out_per_m:
            c[3].metric("Coût", f"{(ans.tokens_in * fa.s.price_in_per_m + ans.tokens_out * fa.s.price_out_per_m) / 1e6:.5f} $")
        c[4].metric("Outils", len(ans.tools_called))
        if ans.abstained:
            st.info("Abstention : le corpus ne contient pas la réponse.")
        with st.expander("Trace de l'exécution (JSONL)"):
            for e in ans.trace:
                st.code(json.dumps(e, ensure_ascii=False, indent=1, default=str), language="json")


# ------------------------------------------------------------------ historique
for h in S.history:
    with st.chat_message(h["role"]):
        if h["role"] == "user":
            st.markdown(h["text"])
        else:
            st.caption(f"Niveau {h['level']} · {config.LEVEL_NAMES[h['level']]}")
            show(h["ans"], st.container())

# ------------------------------------------------------------------ action en attente de confirmation
if S.pending:
    p = S.pending
    with st.chat_message("assistant"):
        st.warning(f"⚠️ **Action à confirmer : `{p['ans'].pending['tool']}`** — elle n'est PAS exécutée tant que vous n'avez pas validé.")
        prev = p["ans"].pending["preview"]
        st.markdown(f"**Recettes :** {', '.join(prev['recipes'])} · **{prev['servings']} personnes** · estimation **{prev['total_estimate_eur']} €**")
        st.table([{"Article": i["name"], "Quantité": f"{i['quantity']:g} {i['unit']}", "Coût estimé (€)": i["est_cost_eur"]} for i in prev["items"]])
        if prev.get("already_have_skipped"):
            st.caption("Déjà en stock (non listé) : " + ", ".join(prev["already_have_skipped"]))
        c1, c2 = st.columns(2)
        ok, no = c1.button("✅ Confirmer l'envoi", type="primary"), c2.button("❌ Annuler")
        if ok or no:
            tr = Trace(p["level"], "(reprise après confirmation)")
            try:
                ans = fa.resume(p["level"], p["ans"].state, ok, p["env"], tr)
            except Exception as e:      # l'action a déjà été exécutée (ou refusée) : on ne la repropose pas
                S.pending = None
                st.error(f"Appel au modèle impossible après la confirmation : {e}. "
                         f"{'La liste a bien été envoyée (voir ' + S.out_dir + ').' if ok else 'Rien n’a été envoyé.'}")
                st.stop()
            S.pending = None
            if ans.status == "pending_confirmation":
                S.pending = {"ans": ans, "env": p["env"], "level": p["level"]}
            S.history.append({"role": "assistant", "level": p["level"], "ans": ans})
            st.rerun()

# ------------------------------------------------------------------ saisie
q = st.chat_input("Ex. : Il me reste des pommes de terre et du fromage râpé, que cuisiner ?", disabled=S.pending is not None)
if q:
    S.history.append({"role": "user", "text": q})
    with st.chat_message("user"):
        st.markdown(q)
    env = make_env()
    with st.spinner("Réflexion…"):
        try:
            ans = fa.ask(level, q, env, confirm=None)     # confirm=None → l'agent s'arrête et demande validation
        except Exception as e:                        # clé / modèle / réseau : message lisible plutôt qu'une pile Python
            S.history.pop()
            st.error(f"Appel au modèle impossible : {e}")
            st.stop()
    Path(config.TRACES_DIR).mkdir(exist_ok=True)
    with open(config.TRACES_DIR / "app_traces.jsonl", "a", encoding="utf-8") as f:
        for e in ans.trace:
            f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
    if ans.status == "pending_confirmation":
        S.pending = {"ans": ans, "env": env, "level": level}
    S.history.append({"role": "assistant", "level": level, "ans": ans})
    st.rerun()
