# AIOS-onderwijs Spirometrie Simulator – realistische flow–volume loop + demo (lopende beelden)
# Run met: streamlit run spirometrie_simulator.py
#
# Doel: klinisch herkenbare (didactische) flow–volume loops met expiratie boven en inspiratie onder de x-as.
# Extra: demo-modus om een "lopende" spirometrie te volgen langs klassieke patronen.
# Let op: dit blijft een educatieve benadering, geen exacte longfysiologie.

import numpy as np
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="AIOS Spirometrie Onderwijs", layout="wide")

st.title("🫁 Spirometrie – AIOS onderwijs")
st.markdown(
    "Zo realistisch mogelijke **flow–volume loop** voor onderwijs: **expiratie boven** en **inspiratie onder** de x-as, "
    "als **één doorlopende rode lijn**. Sliders, grafiek en tabel zijn gekoppeld. **Assen blijven vast**; alleen de curve verandert."
)

# =====================
# Klassieke beelden (presets)
# =====================
# Keuze van parameters is didactisch: bedoeld om de traditionele vormen te benaderen.
# - Normaal: hoge vroege PEF, vrij lineaire daling
# - COPD: lagere PEF + duidelijke concaviteit (scooping)
# - Verdacht restrictief: lage FVC (smalle lus), ratio relatief behouden
# - Astma: obstructief patroon, vaak minder "fixed" dan COPD; concaviteit aanwezig, PEF relatief beter

presets = {
    "Normaal": {"FVC": 5.0, "ratio": 0.80, "PEF": 8.0},
    "COPD": {"FVC": 4.3, "ratio": 0.50, "PEF": 4.5},
    "Verdacht restrictief": {"FVC": 3.0, "ratio": 0.82, "PEF": 6.5},
    "Astma": {"FVC": 5.0, "ratio": 0.60, "PEF": 6.5},
}

DEMO_SEQUENCE = ["Normaal", "COPD", "Verdacht restrictief", "Astma"]

# =====================
# State helpers
# =====================

def set_measured_from_preset(name: str) -> None:
    p = presets[name]
    st.session_state.FVC_meas = float(p["FVC"])
    st.session_state.ratio_meas = float(p["ratio"])
    st.session_state.PEF_meas = float(p["PEF"])


def on_preset_change() -> None:
    set_measured_from_preset(st.session_state.preset_name)


def demo_step(delta: int) -> None:
    idx = int(st.session_state.demo_idx)
    idx = (idx + delta) % len(DEMO_SEQUENCE)
    st.session_state.demo_idx = idx
    set_measured_from_preset(DEMO_SEQUENCE[idx])


# =====================
# Sidebar – modus
# =====================
st.sidebar.header("Modus")
mode = st.sidebar.radio(
    "Kies modus",
    ["Interactief aanpassen", "Lopende demo (beelden volgen)"],
    index=0,
)

# Init state
if "FVC_meas" not in st.session_state:
    set_measured_from_preset("Normaal")
if "demo_idx" not in st.session_state:
    st.session_state.demo_idx = 0

# =====================
# Sidebar – instellingen
# =====================
st.sidebar.header("Instellingen")

# Presetselectie
st.sidebar.selectbox(
    "Preset",
    list(presets.keys()),
    key="preset_name",
    on_change=on_preset_change,
)

# In demo-modus: forceer preset gelijk aan demo-step
if mode == "Lopende demo (beelden volgen)":
    # Zet preset UI gelijk aan huidige demo (zonder extra rerun-loops)
    current_name = DEMO_SEQUENCE[int(st.session_state.demo_idx)]
    if st.session_state.get("preset_name") != current_name:
        st.session_state.preset_name = current_name
        set_measured_from_preset(current_name)

    st.sidebar.subheader("Demo besturing")
    c1, c2, c3 = st.sidebar.columns(3)
    with c1:
        if st.button("⟵", use_container_width=True):
            demo_step(-1)
    with c2:
        st.write(" ")
        st.markdown(f"**{DEMO_SEQUENCE[int(st.session_state.demo_idx)]}**")
    with c3:
        if st.button("⟶", use_container_width=True):
            demo_step(+1)

    autoplay = st.sidebar.toggle("Autoplay", value=False)
    interval_ms = st.sidebar.slider("Interval (ms)", 800, 4000, 1600, 100)

    if autoplay:
        # Autorefresh triggert rerun; bij elke rerun schuiven we 1 stap door.
        # key zorgt dat de autorefresh-instance stabiel blijft.
        st.autorefresh(interval=interval_ms, key="demo_autorefresh")
        # Doorstappen op elke refresh
        demo_step(+1)

st.sidebar.subheader("Voorspeld / LLN")
FVC_pred = st.sidebar.slider("Voorspelde FVC (L)", 3.0, 7.0, 5.0, 0.1, key="FVC_pred")
FEV1_pred = st.sidebar.slider("Voorspelde FEV1 (L)", 1.0, 6.0, 4.0, 0.1, key="FEV1_pred")
PEF_pred = st.sidebar.slider("Voorspelde PEF (L/s)", 2.0, 12.0, 8.0, 0.1, key="PEF_pred")
LLN_ratio = st.sidebar.slider("LLN FEV1/FVC", 0.55, 0.75, 0.70, 0.01, key="LLN_ratio")
LLN_FVC = st.sidebar.slider("LLN FVC (L)", 1.5, 6.5, 4.0, 0.1, key="LLN_FVC")

st.sidebar.subheader("Gemeten")
# In demo-modus tonen we de sliders read-only door ze te disablen.
disabled_meas = mode == "Lopende demo (beelden volgen)"
FVC = st.sidebar.slider(
    "Gemeten FVC (L)",
    1.5,
    7.0,
    float(st.session_state.FVC_meas),
    0.1,
    key="FVC_meas",
    disabled=disabled_meas,
)
ratio = st.sidebar.slider(
    "Gemeten FEV1/FVC",
    0.30,
    0.90,
    float(st.session_state.ratio_meas),
    0.01,
    key="ratio_meas",
    disabled=disabled_meas,
)
PEF = st.sidebar.slider(
    "Gemeten PEF (L/s)",
    2.0,
    10.0,
    float(st.session_state.PEF_meas),
    0.1,
    key="PEF_meas",
    disabled=disabled_meas,
)

# =====================
# Afgeleide waarden
# =====================
FVC = float(max(FVC, 0.2))
PEF = float(max(PEF, 0.2))
ratio = float(np.clip(ratio, 0.05, 0.95))

FEV1 = ratio * FVC
ratio_pred = (FEV1_pred / FVC_pred) if FVC_pred > 0 else np.nan

# =====================
# Realistische flow–volume lus (didactisch)
# Conventie (consistent met onderwijsfiguren):
# - X-as = uitgeblazen volume (L): 0 -> FVC
# - Expiratie: boven x-as, start (0,0), piek vroeg (PEF), eind (FVC,0)
# - Inspiratie: onder x-as, terug van (FVC,0) naar (0,0)
# =====================

# Vaste asschalen (constante schaal voor onderwijs)
X_MAX = 7.0
Y_MAX = 12.0

# Obstructie-mate (0..1): gebaseerd op verhouding t.o.v. LLN
# Kleiner ratio (onder LLN) -> hoger obstr.
obstr = float(np.clip((LLN_ratio - ratio) / 0.25, 0.0, 1.0))

# --- Expiratoire tak ---
N_EXP = 750
x_exp = np.linspace(0.0, FVC, N_EXP)
u = x_exp / FVC  # 0..1

# PEF vroeg; bij obstructie later en minder steil
alpha = float(np.clip(0.11 + 0.10 * obstr, 0.08, 0.24))

# Vroege piek (gamma-achtig) met piek bij u≈alpha
rise = (u / alpha) * np.exp(1.0 - (u / alpha))

# Dalende limb:
# - normaal: relatief geleidelijk
# - obstructie: "scooping" via extra exponential term
b = 0.22 + 0.25 * obstr
k = 0.0 + 3.6 * obstr

decay = (1.0 - u) ** b
scoop = np.exp(-k * (u**1.25))

flow_exp_raw = rise * decay * scoop
flow_exp_raw[0] = 0.0
flow_exp_raw[-1] = 0.0

mx = float(np.max(flow_exp_raw)) if float(np.max(flow_exp_raw)) > 0 else 1.0
flow_exp = PEF * (flow_exp_raw / mx)

# --- Inspiratoire tak ---
# Inspiratie: ronder, piek rond midden, magnitude meestal lager dan PEF.
# Bij obstructie vaak minder aangedaan dan expiratie.
PIF = float(np.clip(0.75 * PEF + 0.10 * PEF * (1 - obstr), 0.3, 0.95 * Y_MAX))

N_INSP = 520
x_insp = np.linspace(FVC, 0.0, N_INSP)
w = np.linspace(0.0, 1.0, N_INSP)

alpha_i = 0.45
rise_i = (w / alpha_i) * np.exp(1.0 - (w / alpha_i))
decay_i = (1.0 - w) ** 0.18
flow_insp_raw = rise_i * decay_i
flow_insp_raw[0] = 0.0
flow_insp_raw[-1] = 0.0

mxi = float(np.max(flow_insp_raw)) if float(np.max(flow_insp_raw)) > 0 else 1.0
flow_insp = -PIF * (flow_insp_raw / mxi)

# Eén doorlopende lus
volume_loop = np.concatenate(([0.0], x_exp, x_insp, [0.0]))
flow_loop = np.concatenate(([0.0], flow_exp, flow_insp, [0.0]))

# =====================
# Interpretatie
# =====================
if ratio < LLN_ratio:
    interpretation = "Obstructief patroon (FEV1/FVC < LLN)"
elif (FVC < LLN_FVC) and (ratio >= LLN_ratio):
    interpretation = "Restrictief patroon verdacht (FVC < LLN en FEV1/FVC ≥ LLN)"
else:
    interpretation = "Normaal patroon"

# =====================
# Layout
# =====================
col1, col2 = st.columns([2, 1])

with col1:
    fig, ax = plt.subplots()

    ax.plot(volume_loop, flow_loop, linewidth=2, color="red", label="Flow–volume loop")

    # Zwarte nul-lijn en assen
    ax.axhline(0, color="black", linewidth=1)

    # Vaste schalen
    ax.set_xlim(0.0, X_MAX)
    ax.set_ylim(-Y_MAX, Y_MAX)

    # Labels
    ax.set_xlabel("Volume uitgeblazen (L)", color="black")
    ax.set_ylabel("Flow (L/s)", color="black")
    ax.set_title("Flow–Volume Loop")

    for spine in ax.spines.values():
        spine.set_color("black")
    ax.tick_params(axis="both", colors="black")

    ax.grid(True)
    ax.legend()
    st.pyplot(fig)

with col2:
    st.subheader("Spirometrieparameters")

    fvc_pct = 100 * (FVC / FVC_pred) if FVC_pred else np.nan
    fev1_pct = 100 * (FEV1 / FEV1_pred) if FEV1_pred else np.nan

    st.table(
        {
            "Parameter": ["FVC", "FEV1", "FEV1/FVC", "PEF"],
            "Gemeten": [
                f"{FVC:.2f} L",
                f"{FEV1:.2f} L",
                f"{ratio:.2f}",
                f"{PEF:.1f} L/s",
            ],
            "Voorspeld": [
                f"{FVC_pred:.2f} L",
                f"{FEV1_pred:.2f} L",
                f"{ratio_pred:.2f}",
                f"{PEF_pred:.1f} L/s",
            ],
            "% voorspeld": [
                f"{fvc_pct:.0f}%",
                f"{fev1_pct:.0f}%",
                "–",
                "–",
            ],
            "LLN": [
                f"{LLN_FVC:.2f} L",
                "–",
                f"{LLN_ratio:.2f}",
                "–",
            ],
        }
    )

    st.subheader("Interpretatie")
    st.markdown(f"### {interpretation}")
    st.caption("Regelset: obstructie bij FEV1/FVC < LLN; restrictie-verdacht bij FVC < LLN met behouden ratio.")

st.caption("Educatieve simulatie voor AIOS – klassieke vormen (normaal/COPD/restrictief verdacht/astma), geen exacte longfysiologie.")
