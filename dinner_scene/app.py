"""The Dinner Scene — a narrative game about loyalty vs ambition."""

import json
from pathlib import Path

import streamlit as st

# --- Page config (must be first Streamlit call) ---
st.set_page_config(
    page_title="The Dinner Scene",
    page_icon="\u2014",
    layout="centered",
    initial_sidebar_state="expanded",
)

# --- Load data ---
BASE_DIR = Path(__file__).parent


@st.cache_data
def load_dialogue():
    with open(BASE_DIR / "dialogue.json") as f:
        return json.load(f)


@st.cache_data
def load_endings():
    with open(BASE_DIR / "endings.json") as f:
        return json.load(f)


dialogue = load_dialogue()
endings = load_endings()

# --- Session state init ---
DEFAULTS = {
    "current_node": "node_1",
    "loyalty": 50,
    "ambition": 50,
    "history": [],
    "game_complete": False,
    "ending_key": None,
    "play_count": 0,
    "past_paths": [],
}

for key, default in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default


# --- Helpers ---
def clamp(value, lo=0, hi=100):
    return max(lo, min(hi, value))


def calculate_strain(loyalty, ambition):
    return abs(loyalty - ambition) / 2


def determine_ending(loyalty, ambition):
    strain = calculate_strain(loyalty, ambition)
    if strain < 10:
        return "aligned_but_capped"
    elif loyalty > ambition + 30:
        return "loyal_but_limited"
    elif ambition > loyalty + 30:
        return "rising_but_isolated"
    else:
        return "balanced_but_fragile"


def get_strain_label(strain):
    if strain < 10:
        return "Stable"
    elif strain < 20:
        return "Tension emerging"
    elif strain < 30:
        return "Significant strain"
    else:
        return "Critical"


def get_partner_emotion(strain):
    if strain < 12:
        return "Engaged, present"
    elif strain < 22:
        return "Guarded, watching closely"
    else:
        return "Distant, hurting"


def was_previously_chosen(node_id, choice_index):
    """Check if this choice was picked in any prior playthrough."""
    for past in st.session_state.past_paths:
        for entry in past:
            if entry["node_id"] == node_id and entry["choice_index"] == choice_index:
                return True
    return False


def restart_game():
    st.session_state.past_paths.append(list(st.session_state.history))
    st.session_state.play_count += 1
    st.session_state.current_node = "node_1"
    st.session_state.loyalty = 50
    st.session_state.ambition = 50
    st.session_state.history = []
    st.session_state.game_complete = False
    st.session_state.ending_key = None


def make_choice(node_id, choice_index, choice_data):
    """Callback for choice buttons."""
    st.session_state.loyalty = clamp(
        st.session_state.loyalty + choice_data["loyalty_delta"]
    )
    st.session_state.ambition = clamp(
        st.session_state.ambition + choice_data["ambition_delta"]
    )
    st.session_state.history.append(
        {"node_id": node_id, "choice_index": choice_index}
    )
    next_node = choice_data["next_node"]
    if next_node == "ending":
        st.session_state.game_complete = True
        st.session_state.ending_key = determine_ending(
            st.session_state.loyalty, st.session_state.ambition
        )
    else:
        st.session_state.current_node = next_node


# --- Current metrics ---
loyalty = st.session_state.loyalty
ambition = st.session_state.ambition
strain = calculate_strain(loyalty, ambition)

# --- Sidebar ---
with st.sidebar:
    st.header("Scene Dashboard")

    nodes_visited = len(st.session_state.history)
    total_nodes = 4
    if st.session_state.game_complete:
        st.caption(f"Scene {total_nodes} of {total_nodes} — Complete")
        st.progress(1.0)
    else:
        st.caption(f"Scene {nodes_visited + 1} of {total_nodes}")
        st.progress(nodes_visited / total_nodes)

    st.divider()

    st.markdown("**Loyalty**")
    st.progress(loyalty / 100)
    st.caption(f"{loyalty}/100")

    st.markdown("**Ambition**")
    st.progress(ambition / 100)
    st.caption(f"{ambition}/100")

    st.divider()

    strain_label = get_strain_label(strain)
    st.markdown("**Strain**")
    st.progress(min(strain / 50, 1.0))
    st.caption(f"{strain:.0f} — {strain_label}")

    st.divider()

    emotion = get_partner_emotion(strain)
    st.markdown(f"**Her:** *{emotion}*")

    if st.session_state.play_count > 0:
        st.divider()
        st.caption(f"Playthrough #{st.session_state.play_count + 1}")

# --- Main area ---
st.title("The Dinner Scene")
st.caption("A conversation about loyalty, ambition, and the distance between them.")

st.markdown("---")

if not st.session_state.game_complete:
    # --- Active game ---
    node_id = st.session_state.current_node
    node = dialogue[node_id]

    # Show previous response if we have history
    if st.session_state.history:
        last = st.session_state.history[-1]
        last_node = dialogue[last["node_id"]]
        last_choice = last_node["choices"][last["choice_index"]]
        st.markdown(f"> **You:** {last_choice['response_text']}")
        st.markdown("")

    # Scene context
    st.markdown(f"*{node['scene_context']}*")
    st.markdown("")

    # Partner dialogue
    st.markdown(f"**Her:** \"{node['partner_dialogue']}\"")

    st.markdown("---")

    # Choice buttons
    choices = node["choices"]

    # Check if all choices were previously chosen (safety valve)
    all_chosen = all(
        was_previously_chosen(node_id, i) for i in range(len(choices))
    )

    for i, choice in enumerate(choices):
        previously_chosen = was_previously_chosen(node_id, i) and not all_chosen
        col1, col2 = st.columns([6, 1])
        with col1:
            st.button(
                choice["label"],
                key=f"choice_{node_id}_{i}",
                use_container_width=True,
                disabled=previously_chosen,
                on_click=make_choice,
                args=(node_id, i, choice),
            )
        with col2:
            if was_previously_chosen(node_id, i):
                st.caption("*(chosen)*")

else:
    # --- Ending screen ---
    ending = endings[st.session_state.ending_key]

    # Show the final response that led here
    if st.session_state.history:
        last = st.session_state.history[-1]
        last_node = dialogue[last["node_id"]]
        last_choice = last_node["choices"][last["choice_index"]]
        st.markdown(f"> **You:** {last_choice['response_text']}")
        st.markdown("")

    st.markdown(f"### {ending['title']}")
    st.markdown("")
    st.markdown(f"*{ending['closing_scene']}*")

    st.markdown("---")

    st.markdown(f"**Her:** \"{ending['partner_final_line']}\"")

    st.markdown("---")

    st.markdown(f"*{ending['reflection']}*")

    st.markdown("---")

    # Final metrics
    col1, col2, col3 = st.columns(3)
    col1.metric("Loyalty", loyalty)
    col2.metric("Ambition", ambition)
    col3.metric("Strain", f"{strain:.0f}")

    st.markdown("")

    st.button(
        "Play Again",
        use_container_width=True,
        on_click=restart_game,
    )
