import os
import random
import threading

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Pub Golf", page_icon="⛳")

STROKES = {"spill": 1, "toilet": 1, "vom": 3, "broken": 3, "hazard": 1}

HAZARDS = [
    "Prohibido decir 'Sí' o 'No'",
    "Sin guey ni groserías",
    "Solo preguntas",
    "Acento extranjero",
    "Apodos obligatorios",
    "Hablar en tercera persona",
    "Mano contraria",
    "Sin apoyar el vaso",
    "Sin pantallas",
]

NOMBRES = ["Pato", "Aaron", "Mario", "Camilo", "Mati", "Manuel"]


@st.cache_resource
def get_state():
    """Estado compartido por todos los celulares mientras la app esté despierta."""
    return {
        "lock": threading.Lock(),
        "jugadores": [
            {"id": i + 1, "nombre": n, "sips": 0, "par": 0, "strokes": 0, "hoyo": 0}
            for i, n in enumerate(NOMBRES)
        ],
        "hoyos": [
            {
                "hoyo": 1,
                "nombre": "Capuccino",
                "bebida": "cerveza",
                "par": 4,
                "hazard": "Vuelta en tu propio eje",
            }
        ],
    }


state = get_state()


def termino_golf(sips, par):
    if sips == 1:
        return "Hole in One"
    diferencia = max(-3, min(3, sips - par))
    terminos = {
        -3: "Albatross",
        -2: "Eagle",
        -1: "Birdie",
        0: "Par",
        1: "Bogey",
        2: "Double Bogey",
        3: "Un desastre",
    }
    return terminos[diferencia]


def anotar_sips(id_jugador, hoyo, sips):
    with state["lock"]:
        jugador = next(j for j in state["jugadores"] if j["id"] == id_jugador)
        jugador["sips"] += sips
        jugador["par"] += sips - hoyo["par"]
        jugador["hoyo"] += 1
    return termino_golf(sips, hoyo["par"])


def aplicar_stroke(id_jugador, tipo):
    penalizacion = STROKES[tipo]
    with state["lock"]:
        jugador = next(j for j in state["jugadores"] if j["id"] == id_jugador)
        jugador["strokes"] += penalizacion
        jugador["sips"] += penalizacion
        jugador["par"] += penalizacion


def anadir_hoyo(nombre, bebida, par):
    with state["lock"]:
        numero = max(h["hoyo"] for h in state["hoyos"]) + 1
        state["hoyos"].append(
            {
                "hoyo": numero,
                "nombre": nombre,
                "bebida": bebida,
                "par": par,
                "hazard": random.choice(HAZARDS),
            }
        )


jugadores = state["jugadores"]
hoyos = state["hoyos"]

# --- Encabezado ---
logo = os.path.join(os.path.dirname(__file__), "static", "pogo.png")
if os.path.exists(logo):
    st.image(logo)
else:
    st.title("⛳ Pub Golf")

# --- Sidebar: añadir hoyo ---
st.sidebar.title("Añadir hoyo")
nombre = st.sidebar.text_input("Nombre")
bebida = st.sidebar.text_input("Bebida")
par = st.sidebar.number_input("Par", min_value=1, value=4)
if st.sidebar.button("Añadir hoyo"):
    if not nombre.strip() or not bebida.strip():
        st.sidebar.error("Pon nombre y bebida")
    else:
        anadir_hoyo(nombre.strip(), bebida.strip(), int(par))
        st.rerun()

# --- Mensaje del último score ---
mensaje = st.session_state.pop("mensaje", None)
if mensaje:
    st.toast(mensaje)
    if "Hole in One" in mensaje:
        st.balloons()

tab1, tab2, tab3 = st.tabs(["Hoyos", "Keep score", "Leaderboard"])

# --- Hoyos ---
with tab1:
    st.subheader("Hoyos")
    df = pd.DataFrame(hoyos).sort_values(by="hoyo")
    st.dataframe(df, hide_index=True)

# --- Keep score + strokes ---
with tab2:
    st.subheader("Keep score")
    hoyo = st.selectbox(
        "Hoyo",
        hoyos,
        format_func=lambda h: f"{h['hoyo']} - {h['nombre']} (par {h['par']})",
    )
    c1, c2 = st.columns(2)
    with c1:
        jugador = st.selectbox(
            "Jugador", jugadores, format_func=lambda j: j["nombre"], key="jug_score"
        )
    with c2:
        sips = st.number_input("Sips", min_value=1, value=1)

    st.warning(f"☠️ Hazard: {hoyo['hazard']}. ¡Cuidado!")

    if st.button("Update score", use_container_width=True):
        termino = anotar_sips(jugador["id"], hoyo, int(sips))
        st.session_state.mensaje = f"{jugador['nombre']} hizo {termino}"
        st.rerun()

    st.subheader("Strokes")
    c3, c4 = st.columns(2)
    with c3:
        jugador_s = st.selectbox(
            "Jugador", jugadores, format_func=lambda j: j["nombre"], key="jug_stroke"
        )
    with c4:
        tipo = st.selectbox(
            "Tipo de stroke",
            list(STROKES.keys()),
            format_func=lambda t: f"{t} (+{STROKES[t]})",
        )
    if st.button("Aplicar stroke", use_container_width=True):
        aplicar_stroke(jugador_s["id"], tipo)
        st.session_state.mensaje = f"{jugador_s['nombre']}: {tipo} (+{STROKES[tipo]})"
        st.rerun()

# --- Leaderboard ---
with tab3:
    st.subheader("🏆 Leaderboard")
    if st.button("🔄 Actualizar"):
        st.rerun()

    medallas = ["🥇", "🥈", "🥉"]
    ranking = sorted(jugadores, key=lambda j: j["par"])
    for i, j in enumerate(ranking):
        icono = medallas[i] if i < 3 else f"{i + 1}."
        color = "green" if j["par"] < 0 else "red" if j["par"] > 0 else "gray"
        st.markdown(f"### {icono} {j['nombre']}  :{color}[{j['par']:+d}]")

    st.subheader("Jugadores")
    cols = st.columns(3)
    for j in jugadores:
        with cols[(j["id"] - 1) % 3]:
            with st.container(border=True):
                st.subheader(j["nombre"])
                st.write(f"Sips: {j['sips']}")
                st.write(f"Strokes: {j['strokes']}")
                st.write(f"Par: {j['par']}")
                st.write(f"Hoyos: {j['hoyo']}")
