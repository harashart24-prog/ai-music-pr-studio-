import re

import streamlit as st
from google import genai
from google.genai import types

MODEL = "gemini-2.5-flash"

SECTION_MARKERS = [
    ("press_release", r"(?:\d+\.\s*)?TRACK PRESS RELEASE"),
    ("spotify_pitch", r"(?:\d+\.\s*)?SPOTIFY PLAYLIST PITCH"),
    ("instagram", r"(?:\d+\.\s*)?INSTAGRAM CAPTIONS"),
]


def build_track_details(
    track_name: str,
    artist_name: str,
    bpm: str,
    genre: str,
    vibe: str,
) -> str:
    return (
        f'track title: "{track_name}"\n'
        f"artist: {artist_name}\n"
        f"BPM: {bpm}\n"
        f"genre: {genre}\n"
        f"vibe: {vibe}"
    )


def build_prompt(track_details: str) -> str:
    return (
        "You are an elite electronic music PR agent with deep industry connections and "
        "a sharp ear for what moves dance floors and playlist curators alike. "
        "Using the raw track details below, produce the following three deliverables. "
        "Use clear section headers.\n\n"
        "1. TRACK PRESS RELEASE — A polished, publication-ready press release (headline, "
        "dateline, body, boilerplate artist bio, and contact placeholder).\n\n"
        "2. SPOTIFY PLAYLIST PITCH — Write this as an incredibly sharp, well-connected "
        "UK electronic music manager emailing a Spotify curator. Keep it under 100 words. "
        "Tone: casual but highly professional — confident, direct, zero corporate fluff. "
        "Weave in relevant Spotify playlists naturally (not as a bullet list). State exactly "
        "why this track will drive listener engagement: saves, replays, playlist stickiness, "
        "and shareability. No subject line, no sign-off — just the pitch body.\n\n"
        "3. INSTAGRAM CAPTIONS — Three distinct caption variations (short punchy, "
        "story-driven, and hype/teaser). Each should include relevant hashtags.\n\n"
        "Complete all three sections in full. Do not truncate any section.\n\n"
        f"RAW TRACK DETAILS:\n{track_details}"
    )


def generate_campaign(track_details: str) -> str:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    response = client.models.generate_content(
        model=MODEL,
        contents=build_prompt(track_details),
        config=types.GenerateContentConfig(
            temperature=0.7,
            max_output_tokens=4096,
        ),
    )
    return response.text


def parse_sections(text: str) -> dict[str, str]:
    sections: dict[str, str] = {key: "" for key, _ in SECTION_MARKERS}
    positions: list[tuple[int, str, re.Match[str]]] = []

    for key, pattern in SECTION_MARKERS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            positions.append((match.start(), key, match))

    if not positions:
        sections["full"] = text
        return sections

    positions.sort(key=lambda item: item[0])
    for index, (_, key, match) in enumerate(positions):
        start = match.end()
        end = positions[index + 1][0] if index + 1 < len(positions) else len(text)
        body = text[start:end].strip()
        body = re.sub(r"^[\s\-—:]+", "", body)
        sections[key] = body

    return sections


def inject_styles() -> None:
    st.markdown(
        """
        <style>
            .block-container {
                padding-top: 4rem;
                max-width: 900px;
            }
            .app-title {
                font-size: 2.4rem;
                font-weight: 700;
                letter-spacing: -0.03em;
                line-height: 1.2;
                margin-top: 1.5rem;
                margin-bottom: 0.25rem;
                padding-top: 0.5rem;
            }
            .app-subtitle {
                color: #64748b;
                font-size: 1.05rem;
                margin-bottom: 2rem;
            }
            div[data-testid="stVerticalBlockBorderWrapper"] {
                background: #f8fafc;
                border-radius: 12px;
                padding: 0.25rem;
            }
            div.stButton > button[kind="primary"] {
                background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
                color: white;
                font-size: 1.05rem;
                font-weight: 600;
                padding: 0.85rem 1.5rem;
                border-radius: 10px;
                border: none;
                width: 100%;
                box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
            }
            div.stButton > button[kind="primary"]:hover {
                background: linear-gradient(135deg, #1d4ed8 0%, #1e40af 100%);
                color: white;
                border: none;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_result_card(title: str, icon: str, body: str) -> None:
    with st.container(border=True):
        st.markdown(f"### {icon} {title}")
        st.markdown(body)


st.set_page_config(
    page_title="PR Campaign Generator",
    page_icon="🎧",
    layout="centered",
)

inject_styles()

st.markdown('<p class="app-title">Electronic Music PR Studio</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="app-subtitle">Drop in your track details — get a press release, '
    "Spotify pitch, and Instagram captions in seconds.</p>",
    unsafe_allow_html=True,
)

with st.container(border=True):
    st.markdown("#### Track details")
    col1, col2 = st.columns(2)
    with col1:
        track_name = st.text_input("Track name", value="Neon Drift")
        artist_name = st.text_input("Artist name", value="LUNA WAVES")
        bpm = st.text_input("BPM", value="124")
    with col2:
        genre = st.text_input("Genre", value="Melodic techno / progressive house")
        vibe = st.text_area(
            "Vibe",
            value="Euphoric but melancholic, 3am warehouse energy, neon-lit city streets…",
            height=120,
        )

generate_clicked = st.button("Generate PR Campaign", type="primary", use_container_width=True)

if generate_clicked:
    if "GEMINI_API_KEY" not in st.secrets:
        st.error(
            "GEMINI_API_KEY not found. Create `.streamlit/secrets.toml` in this project "
            "(copy from `.streamlit/secrets.toml.example`)."
        )
        st.stop()

    required = {
        "Track name": track_name,
        "Artist name": artist_name,
        "BPM": bpm,
        "Genre": genre,
        "Vibe": vibe,
    }
    missing = [label for label, value in required.items() if not value.strip()]

    if missing:
        st.error(f"Please fill in: {', '.join(missing)}")
    else:
        track_details = build_track_details(
            track_name.strip(),
            artist_name.strip(),
            bpm.strip(),
            genre.strip(),
            vibe.strip(),
        )

        with st.spinner("Crafting your PR campaign…"):
            try:
                raw_output = generate_campaign(track_details)
                sections = parse_sections(raw_output)
            except Exception as exc:
                st.error(f"Something went wrong calling Gemini: {exc}")
                st.stop()

        st.markdown("---")
        st.markdown("## Your campaign")

        if sections.get("full"):
            st.markdown(sections["full"])
        else:
            render_result_card("Track Press Release", "📰", sections["press_release"])
            render_result_card("Spotify Pitch", "🎵", sections["spotify_pitch"])
            render_result_card("Instagram Captions", "📸", sections["instagram"])
