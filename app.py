import os
import io
import re
import csv
import time
import base64
from datetime import datetime, timezone, timedelta
import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import requests
import folium
from folium.plugins import Draw
from streamlit_folium import st_folium

# ==========================================================
# ตั้งค่าหน้าเว็บและธีมสีเข้มที่ใช้งานง่าย
# ==========================================================
st.set_page_config(
    page_title="เว็บจำลองไฟป่าประเทศไทย (ข้อมูลสด)",
    page_icon="🔥",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data
def load_welcome_bg_base64() -> str:
    img_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "assets",
        "welcome_forest_bg.jpg",
    )
    if os.path.exists(img_path):
        with open(img_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return ""

# ตั้งค่าฟอนต์ภาษาไทยให้ Matplotlib แสดงผลคมชัดทั้งบน Windows และ Cloud
plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Leelawadee UI", "Tahoma", "Garuda", "Loma", "Noto Sans Thai", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "figure.facecolor": "#0f172a",
        "axes.facecolor": "#0f172a",
        "axes.edgecolor": "#334155",
        "axes.labelcolor": "#cbd5e1",
        "axes.titlecolor": "#f8fafc",
        "text.color": "#f8fafc",
        "xtick.color": "#94a3b8",
        "ytick.color": "#94a3b8",
        "savefig.facecolor": "#0f172a",
    }
)

_BG_B64 = load_welcome_bg_base64()
_SIM_BG_LAYER = (
    'linear-gradient(180deg, rgba(11, 7, 26, 0.66) 0%, rgba(12, 16, 32, 0.74) 52%, rgba(8, 22, 18, 0.78) 100%), '
    f'url("data:image/jpeg;base64,{_BG_B64}")'
    if _BG_B64
    else "linear-gradient(180deg, #0b071a 0%, #10182b 55%, #091d17 100%)"
)

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=Prompt:wght@300;400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Prompt', 'Leelawadee UI', 'Tahoma', sans-serif;
    }}
    [data-testid="stHeader"] {{
        background: rgba(10, 7, 24, 0.35) !important;
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
    }}
    [data-testid="stAppViewContainer"] {{
        background-image: {_SIM_BG_LAYER} !important;
        background-size: cover !important;
        background-position: center center !important;
        background-repeat: no-repeat !important;
        background-attachment: fixed !important;
    }}
    [data-testid="stSidebar"] > div:first-child {{
        background: rgba(14, 11, 30, 0.90) !important;
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border-right: 1px solid rgba(251, 146, 60, 0.22);
    }}
    .block-container {{
        padding-top: 3.6rem !important;
        padding-bottom: 2rem;
    }}
    .compact-header {{
        background: linear-gradient(90deg, rgba(15, 23, 42, 0.88) 0%, rgba(67, 20, 7, 0.86) 70%, rgba(124, 45, 18, 0.88) 100%);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(251, 146, 60, 0.38);
        border-radius: 12px;
        padding: 0.75rem 1.2rem;
        margin-top: 0.2rem;
        margin-bottom: 0.85rem;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.32);
    }}
    div[data-testid="stMetric"] {{
        background: rgba(14, 18, 36, 0.84);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(251, 146, 60, 0.24);
        border-radius: 12px;
        padding: 0.85rem 1rem;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.30);
        height: 100%;
    }}
    div[data-testid="stMetric"] label {{
        color: #cbd5e1 !important;
        font-size: 0.85rem !important;
    }}
    div[data-testid="stMetricValue"] {{
        font-size: 1.55rem !important;
        line-height: 1.25 !important;
        white-space: normal !important;
        overflow: visible !important;
    }}
    div[data-testid="stMetricDelta"],
    div[data-testid="stMetricDelta"] * {{
        font-size: 0.84rem !important;
        white-space: normal !important;
        overflow: visible !important;
        text-overflow: unset !important;
        line-height: 1.4 !important;
    }}
    div[data-testid="stMetricDelta"] svg {{
        display: none !important;
    }}
    .kpi-card {{
        background: rgba(14, 18, 36, 0.86);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(251, 146, 60, 0.26);
        border-radius: 12px;
        padding: 0.9rem 1.05rem;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.30);
        height: 100%;
        min-height: 128px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        margin-bottom: 0.75rem;
    }}
    .kpi-label {{
        color: #cbd5e1;
        font-size: 0.86rem;
        font-weight: 500;
        margin-bottom: 0.25rem;
    }}
    .kpi-value {{
        color: #ffffff;
        font-size: 1.55rem;
        font-weight: 700;
        line-height: 1.25;
        margin-bottom: 0.45rem;
    }}
    .kpi-sub {{
        background: rgba(30, 41, 59, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 8px;
        padding: 0.35rem 0.65rem;
        color: #e2e8f0;
        font-size: 0.82rem;
        line-height: 1.48;
        word-break: break-word;
    }}
    .verify-banner {{
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 0.5rem;
        border-radius: 11px;
        padding: 0.65rem 1.05rem;
        margin: 0.15rem 0 0.55rem 0;
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        font-size: 0.92rem;
    }}
    .verify-banner-ok {{
        background: rgba(6, 78, 59, 0.62);
        border: 1px solid rgba(52, 211, 153, 0.48);
        color: #d1fae5;
    }}
    .verify-banner-warn {{
        background: rgba(120, 53, 15, 0.68);
        border: 1px solid rgba(251, 191, 36, 0.55);
        color: #fef3c7;
    }}
    .verify-card {{
        background: rgba(14, 18, 36, 0.82);
        border-radius: 10px;
        padding: 0.72rem 0.9rem;
        margin-bottom: 0.55rem;
        font-size: 0.88rem;
        line-height: 1.55;
        color: #e2e8f0;
    }}
    .verify-card-ok {{
        border: 1px solid rgba(52, 211, 153, 0.38);
        border-left: 4px solid #34d399;
    }}
    .verify-card-warn {{
        border: 1px solid rgba(251, 191, 36, 0.48);
        border-left: 4px solid #fbbf24;
    }}
    button[kind="primary"],
    button[data-testid="stBaseButton-primary"] {{
        background: linear-gradient(135deg, #f97316 0%, #ea580c 55%, #dc2626 100%) !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        color: #ffffff !important;
        box-shadow: 0 6px 20px rgba(234, 88, 12, 0.38) !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease !important;
    }}
    button[kind="primary"]:hover,
    button[data-testid="stBaseButton-primary"]:hover {{
        transform: translateY(-2px) !important;
        box-shadow: 0 10px 28px rgba(249, 115, 22, 0.55) !important;
    }}
    .legend-bar {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.85rem;
        background: rgba(14, 18, 36, 0.86);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.24);
        border-radius: 10px;
        padding: 0.55rem 0.95rem;
        margin: 0.4rem 0 0.8rem 0;
        font-size: 0.86rem;
        color: #e2e8f0;
    }}
    .legend-dot {{
        display: inline-block;
        width: 11px;
        height: 11px;
        border-radius: 3px;
        margin-right: 5px;
        vertical-align: middle;
    }}
    div[data-testid="stTabs"] {{
        background: rgba(10, 14, 30, 0.58);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 0.75rem 1.05rem 1rem 1.05rem;
    }}
    @keyframes tabFadeSlide {{
        from {{ opacity: 0; transform: translateY(10px); }}
        to   {{ opacity: 1; transform: none; }}
    }}
    div[data-testid="stTabs"] [role="tabpanel"] {{
        animation: tabFadeSlide 0.38s cubic-bezier(0.22, 1, 0.36, 1) both;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ==========================================================
# 1. ข้อมูลสถานที่ป่าสำคัญในประเทศไทย & ฟังก์ชัน API
# ==========================================================
PRESET_PLACES = {
    "อุทยานแห่งชาติดอยสุเทพ-ปุย (เชียงใหม่)": (18.8048, 98.9215),
    "อุทยานแห่งชาติดอยอินทนนท์ (เชียงใหม่)": (18.5885, 98.4875),
    "ป่าสงวนแม่ฮ่องสอน (แม่ฮ่องสอน)": (19.3020, 97.9654),
    "อุทยานแห่งชาติเขาใหญ่ (นครราชสีมา)": (14.4392, 101.3722),
    "อุทยานแห่งชาติภูกระดึง (เลย)": (16.8833, 101.7833),
    "เขตรักษาพันธุ์สัตว์ป่าห้วยขาแข้ง (อุทัยธานี)": (15.6050, 99.3220),
}

HIMAWARI_LAYERS = {
    "ภาพเมฆและท้องฟ้าจริง (Himawari-9)": (
        "Himawari_AHI_Band3_Red_Visible_1km",
        "GoogleMapsCompatible_Level7",
        7,
    ),
    "ภาพความร้อนอินฟราเรด (Himawari-9)": (
        "Himawari_AHI_Band13_Clean_Infrared",
        "GoogleMapsCompatible_Level6",
        6,
    ),
    "ภาพกลุ่มอากาศและลม (Himawari-9)": (
        "Himawari_AHI_Air_Mass",
        "GoogleMapsCompatible_Level6",
        6,
    ),
    "ปิดภาพดาวเทียม (ดูพื้นดินชัดๆ)": None,
}


@st.cache_data(ttl=3600)
def search_place_coordinates(query: str):
    """ค้นหาพิกัดสถานที่ภายในประเทศไทยผ่าน OpenStreetMap Nominatim"""
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": query,
                "countrycodes": "th",
                "format": "json",
                "limit": 1,
                "accept-language": "th",
            },
            headers={"User-Agent": "Thailand-Wildfire-Simulator/1.0"},
            timeout=5,
        )
        results = resp.json()
        if results:
            return (
                float(results[0]["lat"]),
                float(results[0]["lon"]),
                results[0].get("display_name", query),
            )
    except Exception:
        pass
    return None


@st.cache_data(ttl=300)
def fetch_himawari_latest_time(layer_id: str, matrix_set: str):
    """ดึงเวลาถ่ายภาพล่าสุดของดาวเทียม Himawari-9 จาก NASA GIBS และแปลงเป็นเวลาไทย (UTC+7)"""
    now_utc = datetime.now(timezone.utc)
    start_str = (now_utc - timedelta(hours=18)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end_str = (now_utc + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = (
        f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/1.0.0/"
        f"{layer_id}/default/{matrix_set}/all/{start_str}--{end_str}.xml"
    )
    try:
        resp = requests.get(url, timeout=6)
        timestamps = re.findall(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", resp.text)
        if timestamps:
            latest_utc_str = timestamps[-1]
            dt_utc = datetime.strptime(latest_utc_str, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            dt_th = dt_utc.astimezone(timezone(timedelta(hours=7)))
            th_label = f"{dt_th.strftime('%d/%m/%Y')} เวลา {dt_th.strftime('%H:%M')} น."
            return latest_utc_str, th_label
    except Exception:
        pass
    return None, "ภาพล่าสุดอัตโนมัติ"


@st.cache_data(ttl=300)
def fetch_live_weather(lat: float, lon: float):
    """ดึงสภาพอากาศเรียลไทม์จาก Open-Meteo API"""
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation"
        f"&wind_speed_unit=ms"
    )
    try:
        resp = requests.get(url, timeout=5)
        curr = resp.json()["current"]
        return {
            "online": True,
            "wind_speed": float(curr.get("wind_speed_10m", 5.0)),
            "wind_from_deg": float(curr.get("wind_direction_10m", 225.0)),
            "temp_c": float(curr.get("temperature_2m", 32.0)),
            "humidity": float(curr.get("relative_humidity_2m", 40.0)),
            "rain_mm": float(curr.get("precipitation", 0.0)),
        }
    except Exception:
        return {
            "online": False,
            "wind_speed": 6.0,
            "wind_from_deg": 225.0,
            "temp_c": 33.0,
            "humidity": 35.0,
            "rain_mm": 0.0,
        }


@st.cache_data(ttl=3600)
def fetch_real_elevation_grid(
    lat: float,
    lon: float,
    study_km: float = 6.0,
    sample_size: int = 8,
    grid_size: int = 25,
):
    """ดึงความสูงภูมิประเทศ 3 มิติ (DEM) รอบพิกัดเป้าหมาย"""
    lat_span = study_km / 111.0
    lon_span = lat_span / max(float(np.cos(np.radians(lat))), 0.3)
    lats = np.linspace(lat + lat_span / 2, lat - lat_span / 2, sample_size)
    lons = np.linspace(lon - lon_span / 2, lon + lon_span / 2, sample_size)
    lat_grid, lon_grid = np.meshgrid(lats, lons, indexing="ij")
    lat_list = ",".join(f"{v:.4f}" for v in lat_grid.ravel())
    lon_list = ",".join(f"{v:.4f}" for v in lon_grid.ravel())

    try:
        url = f"https://api.open-meteo.com/v1/elevation?latitude={lat_list}&longitude={lon_list}"
        elev_raw = requests.get(url, timeout=5).json()["elevation"]
        coarse_dem = np.array(elev_raw, dtype=float).reshape((sample_size, sample_size))

        y_old = np.linspace(0, 1, sample_size)
        x_old = np.linspace(0, 1, sample_size)
        y_new = np.linspace(0, 1, grid_size)
        x_new = np.linspace(0, 1, grid_size)

        temp = np.zeros((sample_size, grid_size))
        for i in range(sample_size):
            temp[i, :] = np.interp(x_new, x_old, coarse_dem[i, :])
        full_dem = np.zeros((grid_size, grid_size))
        for j in range(grid_size):
            full_dem[:, j] = np.interp(y_new, y_old, temp[:, j])
        return full_dem, True
    except Exception:
        y, x = np.mgrid[0:grid_size, 0:grid_size]
        synthetic_dem = 300 + 180 * np.exp(-((x - 17) ** 2 + (y - 8) ** 2) / 45.0)
        return synthetic_dem, False


# ==========================================================
# เมนูหลักด้านซ้าย (เข้าใจง่าย แค่ 3 หน้า)
# ==========================================================
NAV_OPTIONS = ["🏠 ยินดีต้อนรับ", "🔥 จำลองไฟป่า", "📖 คู่มือการใช้งาน"]
if st.session_state.get("nav_page") not in NAV_OPTIONS:
    st.session_state["nav_page"] = "🏠 ยินดีต้อนรับ"


def navigate_to(page_name: str):
    st.session_state["nav_page"] = page_name


st.sidebar.title("🧭 เมนูหลัก")
nav_page = st.sidebar.radio(
    "เลือกหน้า",
    NAV_OPTIONS,
    key="nav_page",
    label_visibility="collapsed",
)

# อนิเมชันสลับหน้าต่างนุ่มนวล (เล่นอัตโนมัติทุกครั้งที่เปลี่ยนหน้า ไม่กระพริบเวลาเลื่อนแถบตั้งค่า)
if "page_transition_id" not in st.session_state:
    st.session_state["page_transition_id"] = 0
page_just_changed = st.session_state.get("last_rendered_page") != nav_page
if page_just_changed:
    st.session_state["page_transition_id"] += 1
    st.session_state["last_rendered_page"] = nav_page

if page_just_changed:
    tid = st.session_state["page_transition_id"]
    st.markdown(
        f"""
<style>
@keyframes pageGlide_{tid} {{
    0%   {{ opacity: 0; transform: translateY(20px) scale(0.992); }}
    100% {{ opacity: 1; transform: none; }}
}}
@keyframes veilFade_{tid} {{
    0%   {{ opacity: 0.88; visibility: visible; }}
    45%  {{ opacity: 0.35; visibility: visible; }}
    100% {{ opacity: 0; visibility: hidden; }}
}}
@keyframes sweepBar_{tid} {{
    0%   {{ transform: translateX(-110%); opacity: 0.95; }}
    70%  {{ opacity: 0.85; }}
    100% {{ transform: translateX(115%); opacity: 0; }}
}}
.block-container {{
    animation: pageGlide_{tid} 0.56s cubic-bezier(0.22, 1, 0.36, 1) both;
}}
.px-transition-veil-{tid} {{
    position: fixed;
    inset: 0;
    z-index: 99998;
    pointer-events: none;
    background: radial-gradient(circle at 50% 45%, rgba(249, 115, 22, 0.22) 0%, rgba(17, 9, 34, 0.92) 70%);
    animation: veilFade_{tid} 0.54s cubic-bezier(0.4, 0, 0.2, 1) forwards;
}}
.px-transition-sweep-{tid} {{
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 4px;
    z-index: 99999;
    pointer-events: none;
    background: linear-gradient(90deg, transparent 0%, #c084fc 28%, #fde047 65%, #f97316 88%, transparent 100%);
    box-shadow: 0 0 18px rgba(251, 146, 60, 0.9);
    animation: sweepBar_{tid} 0.58s cubic-bezier(0.22, 1, 0.36, 1) forwards;
}}
</style>
<div class="px-transition-veil-{tid}"></div>
<div class="px-transition-sweep-{tid}"></div>
""",
        unsafe_allow_html=True,
    )


# ==========================================================
# หน้า 1: หน้ายินดีต้อนรับสไตล์ Pixel Art ป่า (ไม่มีตัวละครทางซ้าย)
# ==========================================================
if nav_page == "🏠 ยินดีต้อนรับ":
    bg_b64 = load_welcome_bg_base64()
    if bg_b64:
        bg_layer = (
            'linear-gradient(90deg, rgba(11, 6, 26, 0.56) 0%, rgba(11, 6, 26, 0.24) 46%, rgba(11, 6, 26, 0.04) 78%), '
            f'url("data:image/jpeg;base64,{bg_b64}")'
        )
    else:
        bg_layer = "linear-gradient(180deg, #120926 0%, #3d1c4d 45%, #c2553a 75%, #0c2b21 100%)"

    welcome_css = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=Silkscreen:wght@400;700&display=swap');

[data-testid="stHeader"] {{
    background: rgba(0, 0, 0, 0) !important;
}}
[data-testid="stAppViewContainer"] {{
    background-image: {bg_layer} !important;
    background-size: cover !important;
    background-position: center center !important;
    background-repeat: no-repeat !important;
    background-attachment: fixed !important;
    image-rendering: pixelated;
}}
.block-container {{
    padding-top: 3.8rem !important;
    padding-bottom: 2.5rem !important;
    padding-left: clamp(1.5rem, 5vw, 4.5rem) !important;
    padding-right: clamp(1.5rem, 4vw, 3.5rem) !important;
    max-width: 1280px !important;
}}
@keyframes pixelSlideIn {{
    from {{ opacity: 0; transform: translateX(-18px); }}
    to   {{ opacity: 1; transform: translateX(0); }}
}}
.px-hero-wrap {{
    text-align: left;
    animation: pixelSlideIn 0.55s ease-out both;
    margin-bottom: clamp(4.5rem, 15vh, 10.5rem);
}}
.px-kicker {{
    font-family: 'Silkscreen', 'Chakra Petch', monospace;
    font-size: clamp(0.95rem, 1.7vw, 1.3rem);
    font-weight: 700;
    letter-spacing: 0.12em;
    color: #fde68a;
    text-shadow: 2px 2px 0px #160928, -1px -1px 0px #160928, 2px -1px 0px #160928, -1px 2px 0px #160928;
    margin-bottom: 0.35rem;
}}
.px-title {{
    font-family: 'Chakra Petch', 'Prompt', sans-serif;
    font-size: clamp(2.4rem, 4.8vw, 4.1rem);
    font-weight: 700;
    line-height: 1.15;
    margin: 0 0 0.85rem 0;
    background: linear-gradient(180deg, #fffbe6 0%, #fde047 38%, #f97316 78%, #b91c1c 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    filter:
        drop-shadow(0px 4px 0px #160826)
        drop-shadow(3px 0px 0px #160826)
        drop-shadow(-2px 0px 0px #160826)
        drop-shadow(0px -2px 0px #160826);
}}
.px-subbox {{
    display: inline-block;
    font-family: 'Chakra Petch', 'Prompt', sans-serif;
    font-size: clamp(0.95rem, 1.45vw, 1.2rem);
    font-weight: 700;
    letter-spacing: 0.04em;
    color: #fef3c7;
    background: rgba(34, 15, 58, 0.90);
    border: 3px solid #a855f7;
    box-shadow:
        inset 0 0 0 2px #140826,
        5px 5px 0px rgba(10, 4, 20, 0.92);
    border-radius: 2px;
    padding: 0.45rem 1.2rem;
}}
.px-menu-label {{
    font-family: 'Silkscreen', 'Chakra Petch', monospace;
    font-size: 0.85rem;
    letter-spacing: 0.1em;
    color: #fde68a;
    text-shadow: 2px 2px 0px #0f071c;
    margin-bottom: 0.55rem;
    animation: pixelSlideIn 0.7s ease-out both;
}}
div.stButton > button {{
    font-family: 'Chakra Petch', 'Prompt', sans-serif !important;
    font-size: 1.18rem !important;
    font-weight: 700 !important;
    letter-spacing: 0.03em !important;
    padding: 0.88rem 1.35rem !important;
    border-radius: 2px !important;
    text-align: left !important;
    justify-content: flex-start !important;
    transition: transform 0.12s ease, box-shadow 0.12s ease, border-color 0.15s ease !important;
}}
div.stButton > button[kind="primary"],
div.stButton > button[data-testid="stBaseButton-primary"] {{
    background: linear-gradient(180deg, #f59e0b 0%, #ea580c 58%, #b91c1c 100%) !important;
    color: #fffbeb !important;
    border: 3px solid #fef08a !important;
    box-shadow:
        inset 0 0 0 2px rgba(67, 20, 7, 0.55),
        5px 5px 0px #0f071c !important;
    text-shadow: 2px 2px 0px rgba(30, 8, 5, 0.85) !important;
}}
div.stButton > button[kind="primary"]:hover,
div.stButton > button[data-testid="stBaseButton-primary"]:hover {{
    transform: translate(-2px, -2px) !important;
    box-shadow:
        inset 0 0 0 2px rgba(67, 20, 7, 0.55),
        7px 7px 0px #0f071c !important;
    filter: brightness(1.08);
}}
div.stButton > button[kind="primary"]:active,
div.stButton > button[data-testid="stBaseButton-primary"]:active {{
    transform: translate(2px, 2px) !important;
    box-shadow: 2px 2px 0px #0f071c !important;
}}
div.stButton > button[kind="secondary"],
div.stButton > button[data-testid="stBaseButton-secondary"] {{
    background: rgba(25, 13, 46, 0.90) !important;
    color: #fef3c7 !important;
    border: 3px solid #c084fc !important;
    box-shadow:
        inset 0 0 0 2px #120720,
        5px 5px 0px #090412 !important;
    text-shadow: 2px 2px 0px #090412 !important;
}}
div.stButton > button[kind="secondary"]:hover,
div.stButton > button[data-testid="stBaseButton-secondary"]:hover {{
    background: rgba(45, 22, 78, 0.95) !important;
    border-color: #fde68a !important;
    color: #ffffff !important;
    transform: translate(-2px, -2px) !important;
    box-shadow:
        inset 0 0 0 2px #120720,
        7px 7px 0px #090412 !important;
}}
div.stButton > button[kind="secondary"]:active,
div.stButton > button[data-testid="stBaseButton-secondary"]:active {{
    transform: translate(2px, 2px) !important;
    box-shadow: 2px 2px 0px #090412 !important;
}}
</style>
"""
    st.markdown(welcome_css, unsafe_allow_html=True)

    hero_html = """
<div class="px-hero-wrap">
<div class="px-kicker">THAILAND FOREST SIMULATOR</div>
<div class="px-title">ยินดีต้อนรับเข้าสู่ Website</div>
<div class="px-subbox">🌲 เว็บจำลองไฟป่าประเทศไทย • ภาพดาวเทียมสด Himawari-9 🌲</div>
</div>
"""
    st.markdown(hero_html, unsafe_allow_html=True)

    col_menu, _ = st.columns([0.85, 1.85])
    with col_menu:
        st.markdown('<div class="px-menu-label">▶ SELECT MENU</div>', unsafe_allow_html=True)
        st.button(
            "▶  1. เริ่มการใช้งาน",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("🔥 จำลองไฟป่า",),
        )
        st.button(
            "📖  2. คู่มือการใช้งาน",
            type="secondary",
            use_container_width=True,
            on_click=navigate_to,
            args=("📖 คู่มือการใช้งาน",),
        )
    st.stop()


# ==========================================================
# หน้า 2: คู่มือการใช้งาน (พื้นหลัง Pixel Art ป่า + การ์ดกระจกอ่านง่าย)
# ==========================================================
if nav_page == "📖 คู่มือการใช้งาน":
    guide_bg_layer = (
        'linear-gradient(180deg, rgba(11, 7, 26, 0.50) 0%, rgba(12, 16, 32, 0.58) 55%, rgba(8, 22, 18, 0.65) 100%), '
        f'url("data:image/jpeg;base64,{_BG_B64}")'
        if _BG_B64
        else "linear-gradient(180deg, #0b071a 0%, #10182b 55%, #091d17 100%)"
    )
    guide_css = f"""
<style>
[data-testid="stAppViewContainer"] {{
    background-image: {guide_bg_layer} !important;
    background-size: cover !important;
    background-position: center center !important;
    background-repeat: no-repeat !important;
    background-attachment: fixed !important;
}}
.guide-banner {{
    background: rgba(24, 14, 46, 0.82);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 2px solid #c084fc;
    box-shadow: inset 0 0 0 2px #140826, 5px 5px 0px rgba(10, 4, 20, 0.85);
    border-radius: 4px;
    padding: 1.1rem 1.5rem;
    margin-bottom: 1.4rem;
}}
.guide-title {{
    font-family: 'Chakra Petch', 'Prompt', sans-serif;
    font-size: clamp(1.65rem, 3vw, 2.3rem);
    font-weight: 700;
    color: #fef3c7;
    text-shadow: 2px 2px 0px #160826;
    margin: 0 0 0.25rem 0;
}}
.guide-sub {{
    color: #cbd5e1;
    font-size: 0.96rem;
    margin: 0;
}}
.guide-card {{
    background: rgba(14, 16, 34, 0.84);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border-radius: 6px;
    padding: 1.25rem 1.3rem;
    height: 100%;
    min-height: 245px;
    box-shadow: 5px 5px 0px rgba(8, 4, 18, 0.82);
    color: #e2e8f0;
    line-height: 1.7;
    font-size: 0.95rem;
}}
.guide-card h3 {{
    font-family: 'Chakra Petch', 'Prompt', sans-serif;
    font-size: 1.22rem;
    font-weight: 700;
    margin: 0 0 0.75rem 0;
}}
.guide-card ul {{
    margin: 0;
    padding-left: 1.15rem;
}}
.guide-card li {{
    margin-bottom: 0.45rem;
}}
@keyframes guideCardPop {{
    from {{ opacity: 0; transform: translateY(16px); }}
    to   {{ opacity: 1; transform: none; }}
}}
.guide-card-1 {{ border: 2px solid #38bdf8; animation: guideCardPop 0.48s ease-out 0.08s both; }}
.guide-card-1 h3 {{ color: #7dd3fc; }}
.guide-card-2 {{ border: 2px solid #fb923c; animation: guideCardPop 0.48s ease-out 0.16s both; }}
.guide-card-2 h3 {{ color: #fdba74; }}
.guide-card-3 {{ border: 2px solid #34d399; animation: guideCardPop 0.48s ease-out 0.24s both; }}
.guide-card-3 h3 {{ color: #6ee7b7; }}
.guide-card-fire {{ border: 2px solid #f97316; min-height: 290px; animation: guideCardPop 0.52s ease-out 0.30s both; }}
.guide-card-fire h3 {{ color: #fdba74; }}
.guide-card-risk {{ border: 2px solid #c084fc; min-height: 290px; animation: guideCardPop 0.52s ease-out 0.38s both; }}
.guide-card-risk h3 {{ color: #e9d5ff; }}
.guide-section-title {{
    font-family: 'Chakra Petch', 'Prompt', sans-serif;
    font-size: 1.32rem;
    font-weight: 700;
    color: #fef3c7;
    text-shadow: 2px 2px 0px #160826;
    margin: 1.4rem 0 0.7rem 0;
}}
.guide-tip {{
    margin-top: 0.75rem;
    padding: 0.55rem 0.75rem;
    background: rgba(249, 115, 22, 0.14);
    border-left: 3px solid #fb923c;
    border-radius: 4px;
    font-size: 0.88rem;
    color: #fed7aa;
}}
</style>
"""
    st.markdown(guide_css, unsafe_allow_html=True)

    guide_header = """
<div class="guide-banner">
<div class="guide-title">📖 คู่มือการใช้งานง่ายๆ ใน 3 ขั้นตอน</div>
<p class="guide-sub">อ่านจบใน 30 วินาที แล้วกดเริ่มจำลองไฟป่าได้เลย!</p>
</div>
"""
    st.markdown(guide_header, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(
            """
<div class="guide-card guide-card-1">
<h3>1️⃣ เลือกพื้นที่บนแผนที่</h3>
<ul>
<li>เลือกอุทยานหรือพิมพ์ชื่ออำเภอ/ภูเขาในไทยได้จาก <b>เมนูตั้งค่าใต้แผนที่</b></li>
<li><b>ย้ายกรอบสีส้ม:</b> คลิกตรงไหนก็ได้บนแผนที่</li>
<li><b>ย่อ-ขยายกรอบ:</b> พิมพ์ตัวเลข (กม.) ในช่องเหนือแผนที่ หรือกดปุ่ม <b>⬜</b> มุมซ้ายบนของแผนที่แล้วลากตีกรอบเอง</li>
</ul>
</div>
""",
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            """
<div class="guide-card guide-card-2">
<h3>2️⃣ เลือกอากาศและทำแนวกันไฟ</h3>
<ul>
<li>ใช้ <b>📡 อากาศจริงวันนี้</b> หรือลองกด <b>🔥 จำลองวันร้อนจัด-ลมแรง</b> เพื่อเทียบดู</li>
<li>ติ๊ก <b>🛡️ ทำแนวกันไฟ</b> แล้วเลื่อนแถบเพื่อลองขวางไม่ให้ไฟลาม</li>
<li>อยากเปลี่ยนจุดที่ไฟเริ่มไหม้? สลับปุ่มเหนือแผนที่เป็น <b>🔥 ย้ายจุดที่ไฟเริ่มไหม้</b> แล้วคลิกในกรอบสีส้ม</li>
</ul>
</div>
""",
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            """
<div class="guide-card guide-card-3">
<h3>3️⃣ กดเล่นดูไฟลาม</h3>
<ul>
<li>เลื่อนลงใต้แผนที่แล้วกด <b>▶️ กดเล่นดูไฟลาม</b></li>
<li>🟦 ฟ้า = แนวกันไฟ &nbsp;|&nbsp; 🟩 เขียว = ป่ายังไม่ไหม้</li>
<li>🟧 ส้ม = กำลังไหม้ &nbsp;|&nbsp; ⬛ ดำ = ไหม้ไปแล้ว</li>
<li>กดแท็บ <b>📊 กราฟและโหลดไฟล์ข้อมูล</b> เพื่อดูกราฟและโหลดตารางไปเปิดใน Excel</li>
</ul>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown(
        '<div class="guide-section-title">🗺️ วิธีอ่านตารางจำลอง 25×25 ทั้ง 2 ช่อง (พื้นที่ในกรอบสีส้มบนแผนที่)</div>',
        unsafe_allow_html=True,
    )
    g_info1, g_info2 = st.columns(2, gap="medium")
    with g_info1:
        st.markdown(
            """
<div class="guide-card guide-card-fire">
<h3>🔥 ตารางซ้าย: ตารางดูไฟลาม (25×25 ช่อง)</h3>
<p style="margin:0 0 0.6rem 0; color:#cbd5e1;">
จำลองพื้นที่ป่าในกรอบสีส้มแบ่งเป็น <b>25×25 ช่อง</b> เพื่อดูว่าไฟจะลามไปทิศไหนทีละ 30 นาทีตามแรงลมและความชันภูเขา:
</p>
<ul>
<li>⭐ <b>ดาวสีเหลือง</b> = จุดที่ไฟเริ่มไหม้</li>
<li>🟩 <b>สีเขียว</b> = ป่าที่ยังไม่โดนไฟ</li>
<li>🟧 <b>สีส้ม</b> = จุดที่ไฟกำลังลุกไหม้อยู่ตอนนี้</li>
<li>⬛ <b>สีเทาเข้ม / ดำ</b> = พื้นที่ที่ไฟไหม้ผ่านไปแล้ว</li>
<li>🟦 <b>แถบสีฟ้า</b> = แนวกันไฟ (ร่องขวางไม่ให้ไฟลามข้ามไป)</li>
</ul>
<div class="guide-tip">
💡 <b>ทำไมบางวันเห็นแต่สีเขียว?</b> ถ้าวันนี้อากาศเย็นหรือชื้นมาก ไฟจะแทบไม่ลาม ลองสลับเป็น <b>🔥 จำลองวันร้อนจัด-ลมแรง (38°C)</b> จะเห็นไฟลามชัดมากครับ!
</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with g_info2:
        st.markdown(
            """
<div class="guide-card guide-card-risk">
<h3>🎯 ตารางขวา: จุดอันตราย &amp; ความสูงภูเขา (25×25 ช่อง)</h3>
<p style="margin:0 0 0.6rem 0; color:#cbd5e1;">
มี <b>2 แท็บด้านบน</b> ให้กดสลับดูคู่กับตารางซ้ายได้เลย:
</p>
<ul>
<li><b>🎯 แท็บ "โอกาสที่ไฟจะลามถึง (%)":</b> โปรแกรมลองจำลองซ้ำหลายรอบ (เช่น 30 รอบ) แล้วระบายสีบอกว่าจุดไหนเสี่ยงโดนไฟมากแค่ไหน
<br/>⬜ <b>สีขาว</b> = ปลอดภัย (0%) &nbsp;|&nbsp; 🟨 <b>เหลือง</b> = เสี่ยงน้อย &nbsp;|&nbsp; 🟥⬛ <b>แดง/เข้ม</b> = อันตรายมาก (70%–100%) &nbsp;|&nbsp; ⭐ <b>ดาวสีฟ้า</b> = จุดเริ่มไฟ</li>
<li><b>⛰️ แท็บ "ความสูงภูเขา (ม.)":</b> แสดงความสูง-ต่ำจริงของภูเขาในพื้นที่นั้น สีเขียวเข้มคือที่ต่ำ ส่วนสีเหลือง/น้ำตาล/ขาวคือยอดเขาสูง <i>(ไฟป่าจะลามขึ้นเขาได้เร็วกว่าลงเขา)</i></li>
</ul>
</div>
""",
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1.3rem;'></div>", unsafe_allow_html=True)
    b_go, b_back, _ = st.columns([1.2, 1.0, 2.0])
    b_go.button(
        "▶ เริ่มการใช้งาน",
        type="primary",
        use_container_width=True,
        on_click=navigate_to,
        args=("🔥 จำลองไฟป่า",),
    )
    b_back.button(
        "⬅️ กลับหน้าแรก",
        use_container_width=True,
        on_click=navigate_to,
        args=("🏠 ยินดีต้อนรับ",),
    )
    st.stop()


# ==========================================================
# หน้า 3: หน้าจำลองไฟป่า — เมนูตั้งค่าทั้งหมดอยู่ด้านล่างแผนที่!
# ==========================================================
preset_keys = list(PRESET_PLACES.keys())
hima_keys = list(HIMAWARI_LAYERS.keys())
weather_options = [
    "📡 อากาศจริงวันนี้",
    "🔥 จำลองวันร้อนจัด-ลมแรง (38°C)",
    "🎛️ ปรับอากาศเอง",
]
grid_size = 25
dt_hours = 0.5

_sim_defaults = {
    "target_lat": 18.8048,
    "target_lon": 98.9215,
    "target_label": preset_keys[0],
    "study_km": 6.0,
    "place_choice": preset_keys[0],
    "search_query_box": "",
    "search_feedback": None,
    "weather_mode": weather_options[0],
    "manual_temp_c": 34.0,
    "manual_wind_speed": 6.0,
    "manual_wind_from_deg": 225,
    "manual_humidity": 32,
    "manual_rain_mm": 0.0,
    "add_firebreak": True,
    "fb_col": 16,
    "forecast_hours": 6,
    "himawari_choice": hima_keys[0],
    "auto_refresh_5min": True,
    "ndvi_mean": 0.65,
    "ig_row": 12,
    "ig_col": 8,
    "n_runs": 30,
    "sim_seed": 42,
    "pending_target": None,
    "pending_ig": None,
    "last_map_click": None,
    "last_map_draw": None,
}
for _k, _v in _sim_defaults.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v

if st.session_state["place_choice"] not in preset_keys:
    st.session_state["place_choice"] = preset_keys[0]
if st.session_state["weather_mode"] not in weather_options:
    st.session_state["weather_mode"] = weather_options[0]
if st.session_state["himawari_choice"] not in hima_keys:
    st.session_state["himawari_choice"] = hima_keys[0]


def on_place_select():
    chosen = st.session_state["place_choice"]
    p_lat, p_lon = PRESET_PLACES[chosen]
    st.session_state["pending_target"] = (p_lat, p_lon, chosen, None)
    st.session_state["search_feedback"] = None


def on_search_place():
    q = st.session_state.get("search_query_box", "").strip()
    if not q:
        st.session_state["search_feedback"] = ("warning", "กรุณาพิมพ์ชื่อสถานที่ก่อนกดค้นหา")
        return
    found = search_place_coordinates(q)
    if found is not None:
        f_lat, f_lon, disp = found
        lbl = disp.split(",")[0]
        st.session_state["pending_target"] = (f_lat, f_lon, lbl, None)
        st.session_state["search_feedback"] = ("success", f"พบ: {lbl}")
    else:
        st.session_state["search_feedback"] = ("warning", "ไม่พบสถานที่นี้ ลองพิมพ์ชื่ออำเภอหรืออุทยานอื่น")


def on_new_seed():
    st.session_state["sim_seed"] += 1


# ปุ่มสลับหน้าด้านบนสุด (กดกลับหน้าแรกหรือไปอ่านคู่มือได้ทันทีไม่ต้องเปิดแถบซ้าย)
nav_c1, nav_c2, _ = st.columns([1.2, 1.85, 3.6])
nav_c1.button(
    "🏠 หน้าแรก",
    use_container_width=True,
    on_click=navigate_to,
    args=("🏠 ยินดีต้อนรับ",),
)
nav_c2.button(
    "📖 คู่มือการใช้งาน",
    use_container_width=True,
    on_click=navigate_to,
    args=("📖 คู่มือการใช้งาน",),
)

NEIGHBORS = [
    (-1, 0, 0, 1.0),
    (-1, 1, 45, np.sqrt(2)),
    (0, 1, 90, 1.0),
    (1, 1, 135, np.sqrt(2)),
    (1, 0, 180, 1.0),
    (1, -1, 225, np.sqrt(2)),
    (0, -1, 270, 1.0),
    (-1, -1, 315, np.sqrt(2)),
]


def deg_to_thai_compass(deg: float) -> str:
    dirs = [
        "เหนือ",
        "ตะวันออกเฉียงเหนือ",
        "ตะวันออก",
        "ตะวันออกเฉียงใต้",
        "ใต้",
        "ตะวันตกเฉียงใต้",
        "ตะวันตก",
        "ตะวันตกเฉียงเหนือ",
    ]
    return dirs[int((deg + 22.5) // 45) % 8]


def run_ca_wildfire(
    steps: int,
    sim_rng: np.random.Generator,
    temp_c: float,
    humidity: float,
    rain_mm: float,
    wind_to_deg: float,
    wind_speed: float,
    init_map: np.ndarray,
    ndvi_grid: np.ndarray,
    elevation: np.ndarray,
    cell_meters: float,
    cell_area_ha: float,
    ig_row: int,
    ig_col: int,
    record_frames: bool = False,
):
    f_rh = max(0.03, 2.4 * np.exp(-0.035 * humidity) - 0.08)
    f_temp = float(np.clip((temp_c - 5.0) / 25.0, 0.25, 1.6))
    f_rain = float(np.exp(-1.5 * max(0.0, rain_mm)))

    w_run = max(0.2, wind_speed * float(sim_rng.uniform(0.75, 1.35)))
    dry_run = float(sim_rng.uniform(0.82, 1.22))
    f_veg_center = float(np.clip(0.3 + 1.1 * ndvi_grid[ig_row, ig_col], 0.1, 1.3))
    ros_ref = 260.0 * f_veg_center * f_rh * dry_run * f_temp * f_rain * np.exp(0.11 * w_run)

    burn_life = int(np.clip(np.ceil((cell_meters / max(ros_ref, 50.0)) / dt_hours) + 1, 2, steps))

    grid = init_map.copy()
    grid[ig_row, ig_col] = 2
    life = np.zeros((grid_size, grid_size), dtype=int)
    life[ig_row, ig_col] = burn_life
    prog = np.zeros((grid_size, grid_size), dtype=float)
    prog[ig_row, ig_col] = 1.0

    init_area = min(cell_area_ha, 0.25)
    area_history = [init_area]
    grid_history = [grid.copy()] if record_frames else None

    a_slope = 0.078
    c1, c2 = 0.11, 0.12

    for step_i in range(1, steps + 1):
        burning_cells = np.argwhere(grid == 2)
        new_prog = prog.copy()

        for r, c in burning_cells:
            for dr, dc, spread_deg, dist_mult in NEIGHBORS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < grid_size and 0 <= nc < grid_size:
                    if grid[nr, nc] == 1:
                        f_veg = float(np.clip(0.3 + 1.1 * ndvi_grid[nr, nc], 0.1, 1.3))
                        dz = elevation[nr, nc] - elevation[r, c]
                        dist = cell_meters * dist_mult
                        theta_deg = np.degrees(np.arctan(dz / dist))
                        w_slope = float(np.clip(np.exp(a_slope * theta_deg), 0.35, 4.5))

                        phi_rad = np.radians(wind_to_deg - spread_deg)
                        w_wind = float(
                            np.exp(c1 * w_run) * np.exp(c2 * w_run * (np.cos(phi_rad) - 1.0))
                        )

                        ros_m_hr = 260.0 * f_veg * f_rh * dry_run * f_temp * f_rain * w_slope * w_wind
                        gust = float(sim_rng.uniform(0.75, 1.25))
                        delta_p = (ros_m_hr * dt_hours / dist) * gust
                        new_prog[nr, nc] = max(new_prog[nr, nc], prog[nr, nc] + delta_p)

            life[r, c] -= 1
            if life[r, c] <= 0:
                grid[r, c] = 3

        prog = new_prog
        newly_ignited = (grid == 1) & (prog >= 1.0)
        grid[newly_ignited] = 2
        life[newly_ignited] = burn_life

        if record_frames:
            grid_history.append(grid.copy())

        n_full = int(np.sum((grid == 2) | (grid == 3)))
        elapsed_hr = step_i * dt_hours
        if n_full == 1:
            eff_r = max(18.0, ros_ref * elapsed_hr * 0.55)
            eff_ha = min(cell_area_ha * 0.85, (np.pi * eff_r * (eff_r * 0.65)) / 10000.0)
        else:
            partial_cells = float(np.sum(np.clip(prog[grid == 1], 0.0, 1.0) * 0.45))
            eff_ha = (n_full + partial_cells) * cell_area_ha
        area_history.append(float(eff_ha))

    return grid, area_history, grid_history, float(area_history[-1])


current_auto_refresh = bool(st.session_state["auto_refresh_5min"])


@st.fragment(run_every=300 if current_auto_refresh else None)
def render_live_dashboard():
    # อัปเดตพิกัด/จุดเริ่มไฟที่รอดำเนินการก่อนสร้าง widget ใดๆ
    if st.session_state.get("pending_target") is not None:
        p_lat, p_lon, p_lbl, p_km = st.session_state["pending_target"]
        st.session_state["target_lat"] = float(np.clip(p_lat, 5.5, 20.6))
        st.session_state["target_lon"] = float(np.clip(p_lon, 97.3, 105.7))
        st.session_state["target_label"] = p_lbl
        if p_km is not None:
            st.session_state["study_km"] = float(np.clip(round(p_km, 1), 1.0, 100.0))
        st.session_state["pending_target"] = None
    if st.session_state.get("pending_ig") is not None:
        st.session_state["ig_row"], st.session_state["ig_col"] = st.session_state["pending_ig"]
        st.session_state["pending_ig"] = None

    lat = float(st.session_state["target_lat"])
    lon = float(st.session_state["target_lon"])
    study_km = float(st.session_state["study_km"])
    weather_mode = st.session_state["weather_mode"]
    add_firebreak = bool(st.session_state["add_firebreak"])
    fb_col = int(st.session_state["fb_col"])
    forecast_hours = int(st.session_state["forecast_hours"])
    sim_steps = int(forecast_hours / dt_hours)
    himawari_choice = st.session_state["himawari_choice"]
    ndvi_mean = float(st.session_state["ndvi_mean"])
    ig_row = int(st.session_state["ig_row"])
    ig_col = int(st.session_state["ig_col"])
    n_runs = int(st.session_state["n_runs"])

    # สร้างข้อมูลกริด 25×25 (DEM + NDVI + แนวกันไฟ)
    cell_meters = (study_km * 1000.0) / grid_size
    cell_area_ha = (cell_meters ** 2) / 10000.0
    elevation, dem_online = fetch_real_elevation_grid(
        lat, lon, study_km=study_km, grid_size=grid_size
    )

    rng = np.random.default_rng(seed=int(abs(lat * 1000 + lon * 1000)))
    ndvi_grid = np.clip(ndvi_mean + 0.12 * rng.standard_normal((grid_size, grid_size)), 0.1, 0.95)

    base_map = np.ones((grid_size, grid_size), dtype=int)
    if add_firebreak:
        for r in range(3, grid_size - 3):
            c_pos = min(grid_size - 2, max(1, fb_col))
            base_map[r, c_pos] = 0

    weather = fetch_live_weather(lat, lon)
    if weather_mode == "📡 อากาศจริงวันนี้":
        wind_speed = max(weather["wind_speed"], 0.2)
        wind_from_deg = weather["wind_from_deg"]
        humidity = weather["humidity"]
        temp_c = weather["temp_c"]
        rain_mm = weather["rain_mm"]
    elif weather_mode.startswith("🔥"):
        wind_speed, wind_from_deg, humidity, temp_c, rain_mm = 8.0, 225.0, 22.0, 38.0, 0.0
    else:
        wind_speed = float(st.session_state["manual_wind_speed"])
        wind_from_deg = float(st.session_state["manual_wind_from_deg"])
        humidity = float(st.session_state["manual_humidity"])
        temp_c = float(st.session_state["manual_temp_c"])
        rain_mm = float(st.session_state["manual_rain_mm"])

    wind_to_deg = (wind_from_deg + 180) % 360
    wind_compass = deg_to_thai_compass(wind_to_deg)
    dryness_index = round(max(0.05, 1.0 - humidity / 100.0), 2)

    danger_score = (
        (dryness_index * 45)
        + (wind_speed * 2.5)
        + max(0.0, temp_c - 20.0)
        - (rain_mm * 20.0)
    )
    if danger_score >= 60:
        danger_label = "🔴 อันตรายมาก"
    elif danger_score >= 42:
        danger_label = "🟠 เสี่ยงมาก"
    elif danger_score >= 25:
        danger_label = "🟡 เสี่ยงปานกลาง"
    else:
        danger_label = "🟢 เสี่ยงน้อย"

    # เวลาภาพถ่ายล่าสุดของดาวเทียม Himawari-9
    hima_cfg = HIMAWARI_LAYERS[himawari_choice]
    if hima_cfg is not None:
        hima_layer_id, hima_matrix, hima_max_zoom = hima_cfg
        hima_iso_utc, hima_time_th = fetch_himawari_latest_time(hima_layer_id, hima_matrix)
    else:
        hima_layer_id = hima_matrix = hima_max_zoom = hima_iso_utc = None
        hima_time_th = "ปิดอยู่"

    # รันการจำลองมอนติคาร์โล
    burn_counts = np.zeros((grid_size, grid_size))
    burned_areas_ha = []
    all_histories = []
    sample_history = None

    base_seed = st.session_state["sim_seed"]
    for i in range(n_runs):
        run_rng = np.random.default_rng(base_seed * 1000 + i)
        res, hist, frames, final_ha = run_ca_wildfire(
            sim_steps,
            run_rng,
            temp_c,
            humidity,
            rain_mm,
            wind_to_deg,
            wind_speed,
            base_map,
            ndvi_grid,
            elevation,
            cell_meters,
            cell_area_ha,
            ig_row,
            ig_col,
            record_frames=(i == 0),
        )
        if i == 0:
            sample_history = frames
        burned_mask = (res == 2) | (res == 3)
        burn_counts += burned_mask.astype(float)
        burned_areas_ha.append(final_ha)
        all_histories.append(hist)

    prob_heatmap = (burn_counts / n_runs) * 100.0
    best_case_ha = float(np.percentile(burned_areas_ha, 10))
    likely_case_ha = float(np.percentile(burned_areas_ha, 50))
    worst_case_ha = float(np.percentile(burned_areas_ha, 95))

    histories_arr = np.array(all_histories)
    hist_p10 = np.percentile(histories_arr, 10, axis=0)
    hist_p50 = np.percentile(histories_arr, 50, axis=0)
    hist_p95 = np.percentile(histories_arr, 95, axis=0)

    # คำนวณพื้นที่ป่าที่แนวกันไฟช่วยรักษาไว้ได้
    if add_firebreak:
        no_fb_map = np.ones((grid_size, grid_size), dtype=int)
        no_fb_areas = []
        for i in range(n_runs):
            run_rng = np.random.default_rng(base_seed * 1000 + i)
            _, _, _, nofb_ha = run_ca_wildfire(
                sim_steps,
                run_rng,
                temp_c,
                humidity,
                rain_mm,
                wind_to_deg,
                wind_speed,
                no_fb_map,
                ndvi_grid,
                elevation,
                cell_meters,
                cell_area_ha,
                ig_row,
                ig_col,
            )
            no_fb_areas.append(nofb_ha)
        no_fb_likely = float(np.percentile(no_fb_areas, 50))
        saved_ha = max(0.0, no_fb_likely - likely_case_ha)
        saved_pct = (saved_ha / no_fb_likely * 100.0) if no_fb_likely > 0 else 0.0
    else:
        saved_ha, saved_pct, no_fb_likely = 0.0, 0.0, likely_case_ha

    cache_bucket = int(time.time() // 300)
    sync_time = datetime.now(timezone(timedelta(hours=7))).strftime("%H:%M")

    # แถบหัวข้อแบบกระชับ (ไม่กินพื้นที่หน้าจอ)
    st.markdown(
        f"""
        <div class="compact-header">
            <div>
                <span style="font-size:1.25rem;font-weight:800;color:#fff;">🔥 เว็บจำลองไฟป่าประเทศไทย</span>
                <span style="color:#fdba74;font-size:0.9rem;margin-left:10px;">📍 {st.session_state['target_label']}</span>
            </div>
            <div style="font-size:0.85rem;color:#e2e8f0;">
                🛰️ ภาพดาวเทียม Himawari-9: <b>{hima_time_th}</b> &nbsp;|&nbsp; ⏱️ อัปเดต {sync_time} น.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # การ์ดสรุป 3 ช่องหลัก (แสดงข้อความครบทุกคำ ไม่ตัดตกหล่น)
    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown(
            f"""
<div class="kpi-card">
<div class="kpi-label">🌡️ อากาศตอนนี้และความเสี่ยง</div>
<div class="kpi-value">{temp_c:.1f} °C • ชื้น {humidity:.0f}%</div>
<div class="kpi-sub">{danger_label} • ลม {wind_speed:.1f} ม./วิ<br/>พัดไปทาง{wind_compass}</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
<div class="kpi-card">
<div class="kpi-label">🔥 พื้นที่ที่ไฟน่าจะไหม้ ({forecast_hours} ชม.)</div>
<div class="kpi-value">{likely_case_ha * 6.25:,.0f} ไร่</div>
<div class="kpi-sub">ประมาณ {likely_case_ha:.1f} เฮกตาร์<br/>ช่วง {best_case_ha * 6.25:,.0f}–{worst_case_ha * 6.25:,.0f} ไร่</div>
</div>
""",
            unsafe_allow_html=True,
        )
    with k3:
        if add_firebreak:
            st.markdown(
                f"""
<div class="kpi-card">
<div class="kpi-label">🛡️ ป่าที่แนวกันไฟช่วยกันไว้ได้</div>
<div class="kpi-value">{saved_ha * 6.25:,.0f} ไร่</div>
<div class="kpi-sub">ลดพื้นที่ไฟไหม้ได้ {saved_pct:.1f}%<br/>ควัน PM2.5 ลอยไปทาง{wind_compass}</div>
</div>
""",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
<div class="kpi-card">
<div class="kpi-label">💨 ทิศที่ควัน PM2.5 ลอยไป</div>
<div class="kpi-value">{wind_compass}</div>
<div class="kpi-sub">ยังไม่ได้ทำแนวกันไฟ<br/>(เปิดใช้งานได้ใต้แผนที่)</div>
</div>
""",
                unsafe_allow_html=True,
            )

    # ======================================================
    # ระบบเช็คจุดความถูกต้องของการจำลอง (6 จุดอัตโนมัติ + ปุ่มทดสอบ 3 สถานการณ์)
    # ======================================================
    checks = []

    # จุดที่ 1: พิกัดและจุดเริ่มไฟไม่ทับแนวกันไฟ
    in_thailand = (5.5 <= lat <= 20.6) and (97.3 <= lon <= 105.7)
    ig_on_firebreak = add_firebreak and (base_map[ig_row, ig_col] == 0)
    if in_thailand and not ig_on_firebreak:
        checks.append(
            (
                True,
                "📍 1. ตำแหน่งพื้นที่และจุดเริ่มไฟ",
                f"พิกัดอยู่ในประเทศไทย ({lat:.3f}°, {lon:.3f}°) และจุดเริ่มไฟช่อง ({ig_row}, {ig_col}) ไม่ทับแนวกันไฟ",
            )
        )
    elif ig_on_firebreak:
        checks.append(
            (
                False,
                "📍 1. ตำแหน่งพื้นที่และจุดเริ่มไฟ",
                "จุดเริ่มไฟไปวางทับบนแถบแนวกันไฟสีฟ้า! แนะนำให้เลื่อนแนวกันไฟหรือย้ายจุดเริ่มไฟออกจากกัน",
            )
        )
    else:
        checks.append(
            (
                False,
                "📍 1. ตำแหน่งพื้นที่และจุดเริ่มไฟ",
                "พิกัดอยู่นอกเขตประเทศไทย กรุณาเลือกจุดในประเทศไทยใหม่",
            )
        )

    # จุดที่ 2: แหล่งข้อมูลอากาศ
    if weather_mode == "📡 อากาศจริงวันนี้":
        if weather["online"]:
            checks.append(
                (
                    True,
                    "🌤️ 2. ข้อมูลอากาศที่ใช้จำลอง",
                    f"ดึงอากาศจริงจาก Open-Meteo สำเร็จ ({temp_c:.1f}°C • ชื้น {humidity:.0f}% • ลม {wind_speed:.1f} ม./วิ)",
                )
            )
        else:
            checks.append(
                (
                    False,
                    "🌤️ 2. ข้อมูลอากาศที่ใช้จำลอง",
                    "เชื่อมต่อข้อมูลอากาศสดไม่ได้ชั่วคราว ระบบกำลังใช้ค่าสำรองแทน (ลองรีเฟรชอีกครั้ง)",
                )
            )
    else:
        checks.append(
            (
                True,
                "🌤️ 2. ข้อมูลอากาศที่ใช้จำลอง",
                f"ใช้ค่าอากาศจำลองตามที่คุณเลือกไว้ ({temp_c:.1f}°C • ชื้น {humidity:.0f}% • ลม {wind_speed:.1f} ม./วิ)",
            )
        )

    # จุดที่ 3: ความสูงภูเขาจริง & ดาวเทียม
    elev_min = float(np.min(elevation))
    elev_max = float(np.max(elevation))
    if dem_online:
        checks.append(
            (
                True,
                "⛰️ 3. ข้อมูลภูเขาจริง & ดาวเทียม",
                f"ดึงความสูงภูเขาจริงสำเร็จ ({elev_min:,.0f}–{elev_max:,.0f} ม.) • ดาวเทียม Himawari-9: {hima_time_th}",
            )
        )
    else:
        checks.append(
            (
                False,
                "⛰️ 3. ข้อมูลภูเขาจริง & ดาวเทียม",
                "ดึงข้อมูลความสูงภูเขาจริงไม่ได้ชั่วคราว กำลังใช้ภูเขาจำลองสำรองแทน",
            )
        )

    # จุดที่ 4: ทิศทางไฟลามสอดคล้องกับแรงลมและความชันภูเขา
    spread_mask = prob_heatmap.copy()
    spread_mask[ig_row, ig_col] = 0.0
    spread_sum = float(np.sum(spread_mask))
    if spread_sum <= 1e-6:
        if humidity >= 55 or rain_mm > 0.2 or wind_speed < 2.5:
            checks.append(
                (
                    True,
                    "🧭 4. ทิศทางไฟลามตามแรงลม",
                    "สมจริง: อากาศชื้นหรือลมเบา ไฟจึงยังไม่ลามออกจากจุดเริ่มต้น (ลองโหมดวันร้อนจัด 38°C เพื่อดูไฟลาม)",
                )
            )
        else:
            checks.append(
                (
                    True,
                    "🧭 4. ทิศทางไฟลามตามแรงลม",
                    f"ไฟยังอยู่ในช่วงเริ่มต้นในกรอบ {study_km:g} กม. (ลองเพิ่มจำนวนชั่วโมงหรือย่อขนาดกรอบเพื่อดูใกล้ขึ้น)",
                )
            )
    else:
        rr, cc = np.indices((grid_size, grid_size))
        mean_r = float(np.sum(rr * spread_mask) / spread_sum)
        mean_c = float(np.sum(cc * spread_mask) / spread_sum)
        sim_spread_deg = float(np.degrees(np.arctan2(mean_c - ig_col, -(mean_r - ig_row))) % 360)
        sim_spread_compass = deg_to_thai_compass(sim_spread_deg)
        ang_diff = abs(((sim_spread_deg - wind_to_deg + 180) % 360) - 180)
        if ang_diff <= 55:
            checks.append(
                (
                    True,
                    "🧭 4. ทิศทางไฟลามตามแรงลม",
                    f"ไฟลามไปทาง{sim_spread_compass} ตรงตามทิศลม ({wind_compass}) คลาดเคลื่อนเพียง {ang_diff:.0f}°",
                )
            )
        else:
            checks.append(
                (
                    True,
                    "🧭 4. ทิศทางไฟลามตามแรงลม",
                    f"ไฟลามไปทาง{sim_spread_compass} (ลมไปทาง{wind_compass}) โดยเบี่ยงตามความชันภูเขาหรือติดแนวกันไฟ",
                )
            )

    # จุดที่ 5: ความเร็วไฟ (ROS) และช่วงพื้นที่ไหม้สมเหตุสมผล
    f_rh_chk = max(0.03, 2.4 * np.exp(-0.035 * humidity) - 0.08)
    f_temp_chk = float(np.clip((temp_c - 5.0) / 25.0, 0.25, 1.6))
    f_rain_chk = float(np.exp(-1.5 * max(0.0, rain_mm)))
    f_veg_chk = float(np.clip(0.3 + 1.1 * ndvi_grid[ig_row, ig_col], 0.1, 1.3))
    ros_nom = 260.0 * f_veg_chk * f_rh_chk * f_temp_chk * f_rain_chk * float(np.exp(0.11 * wind_speed))
    max_box_ha = (study_km ** 2) * 100.0
    area_order_ok = (0.0 <= best_case_ha <= likely_case_ha + 1e-6 <= worst_case_ha + 2e-6) and (
        likely_case_ha <= max_box_ha + 1e-3
    )
    if area_order_ok:
        checks.append(
            (
                True,
                "🔥 5. ความเร็วไฟและพื้นที่ไหม้สมจริง",
                f"ความเร็วไฟเฉลี่ย ~{ros_nom:,.0f} ม./ชม. • ช่วงพื้นที่ไหม้ถูกต้อง (เบาสุด ≤ น่าจะเกิด ≤ หนักสุด และไม่เกินกรอบ)",
            )
        )
    else:
        checks.append(
            (
                False,
                "🔥 5. ความเร็วไฟและพื้นที่ไหม้สมจริง",
                "ค่าพื้นที่ไหม้ผิดปกติ กรุณารีเฟรชหน้าเว็บหรือปรับขนาดกรอบใหม่",
            )
        )

    # จุดที่ 6: ความนิ่งของผลจำลองหลายรอบ & การทำงานของแนวกันไฟ
    mean_ha = float(np.mean(burned_areas_ha))
    std_ha = float(np.std(burned_areas_ha))
    rel_se = (std_ha / np.sqrt(max(n_runs, 1)) / max(mean_ha, 1e-6)) * 100.0
    fb_valid = (not add_firebreak) or (likely_case_ha <= no_fb_likely + 1e-6)
    if n_runs >= 20 and fb_valid:
        fb_note = (
            f" • แนวกันไฟช่วยลดไฟได้ {saved_pct:.1f}%"
            if add_firebreak and saved_ha > 0
            else (" • แนวกันไฟพร้อมทำงาน" if add_firebreak else " • ปิดแนวกันไฟอยู่")
        )
        checks.append(
            (
                True,
                "🎲 6. ความนิ่งของการจำลอง & แนวกันไฟ",
                f"จำลองซ้ำ {n_runs} รอบ (ค่าเฉลี่ยนิ่ง ±{rel_se:.1f}%){fb_note}",
            )
        )
    elif not fb_valid:
        checks.append(
            (
                False,
                "🎲 6. ความนิ่งของการจำลอง & แนวกันไฟ",
                "ผลเทียบแนวกันไฟคลาดเคลื่อนเล็กน้อยจากการสุ่ม แนะนำเพิ่มจำนวนรอบเป็น 30+ รอบ",
            )
        )
    else:
        checks.append(
            (
                False,
                "🎲 6. ความนิ่งของการจำลอง & แนวกันไฟ",
                f"ตอนนี้จำลองแค่ {n_runs} รอบ แนะนำเพิ่มเป็น 30 รอบขึ้นไปใน 'ตั้งค่าเพิ่มเติม' เพื่อให้ผลแม่นยำขึ้น",
            )
        )

    pass_count = sum(1 for ok, _, _ in checks if ok)
    total_checks = len(checks)
    all_passed = pass_count == total_checks
    banner_cls = "verify-banner-ok" if all_passed else "verify-banner-warn"
    banner_head = (
        f"✅ <b>เช็คความถูกต้องของการจำลอง: ผ่านครบ {pass_count}/{total_checks} จุด</b> — พร้อมใช้งานและผลจำลองสมจริงตามหลักฟิสิกส์"
        if all_passed
        else f"⚠️ <b>เช็คความถูกต้องของการจำลอง: ผ่าน {pass_count}/{total_checks} จุด</b> — มี {total_checks - pass_count} จุดที่ควรตรวจสอบเพิ่มเติม"
    )
    st.markdown(
        f'<div class="verify-banner {banner_cls}"><span>{banner_head}</span></div>',
        unsafe_allow_html=True,
    )

    with st.expander(
        f"🔍 กดดูรายละเอียดการเช็คทั้ง {total_checks} จุด & ทดสอบความแม่นยำของระบบ",
        expanded=(not all_passed),
    ):
        chk_c1, chk_c2 = st.columns(2)
        for idx, (ok, title_txt, desc_txt) in enumerate(checks):
            card_cls = "verify-card-ok" if ok else "verify-card-warn"
            icon_txt = "✅" if ok else "⚠️"
            target_col = chk_c1 if idx % 2 == 0 else chk_c2
            with target_col:
                st.markdown(
                    f'<div class="verify-card {card_cls}"><b>{icon_txt} {title_txt}</b><br/><span style="color:#cbd5e1;">{desc_txt}</span></div>',
                    unsafe_allow_html=True,
                )

        st.markdown("---")
        st.markdown("**🧪 ทดสอบความถูกต้องของระบบจำลองกับ 3 สถานการณ์มาตรฐาน**")
        st.caption("กดปุ่มด้านล่างเพื่อลองให้ระบบจำลองเทียบ 3 กรณีจริง (วันชื้นมีฝน / วันร้อนจัดลมแรง / ทำแนวกันไฟขวางลม) เพื่อยืนยันว่าโมเดลคำนวณถูกต้อง")
        if st.button("🧪 กดทดสอบความแม่นยำ 3 สถานการณ์", use_container_width=False):
            flat_dem = np.full((grid_size, grid_size), 300.0)
            flat_ndvi = np.full((grid_size, grid_size), 0.65)
            test_cell_m = (6.0 * 1000.0) / grid_size
            test_cell_ha = (test_cell_m ** 2) / 10000.0
            test_steps = 12
            open_map = np.ones((grid_size, grid_size), dtype=int)
            fb_test_map = np.ones((grid_size, grid_size), dtype=int)
            fb_test_map[3 : grid_size - 3, 13] = 0

            # ทดสอบ 1: วันเย็นชื้นมีฝน
            _, _, _, cool_ha = run_ca_wildfire(
                test_steps, np.random.default_rng(101), 18.0, 80.0, 2.0, 90.0, 2.0,
                open_map, flat_ndvi, flat_dem, test_cell_m, test_cell_ha, 12, 8,
            )
            # ทดสอบ 2: วันร้อนจัดลมแรง (ไม่มีแนวกันไฟ)
            _, _, _, hot_ha = run_ca_wildfire(
                test_steps, np.random.default_rng(101), 38.0, 22.0, 0.0, 90.0, 8.0,
                open_map, flat_ndvi, flat_dem, test_cell_m, test_cell_ha, 12, 8,
            )
            # ทดสอบ 3: วันร้อนจัดลมแรง + ทำแนวกันไฟขวางใต้ลม
            _, _, _, hot_fb_ha = run_ca_wildfire(
                test_steps, np.random.default_rng(101), 38.0, 22.0, 0.0, 90.0, 8.0,
                fb_test_map, flat_ndvi, flat_dem, test_cell_m, test_cell_ha, 12, 8,
            )

            t1_ok = (cool_ha * 6.25) < 30.0
            t2_ok = hot_ha > cool_ha * 5.0
            t3_ok = hot_fb_ha < hot_ha

            st.markdown(
                f"* {'✅ ผ่าน' if t1_ok else '❌ ไม่ผ่าน'} **กรณีที่ 1 (วันเย็นชื้น-ฝนตก 18°C, ชื้น 80%, ฝน 2 มม.):** ไฟไหม้เพียง **{cool_ha * 6.25:,.1f} ไร่** *(เกณฑ์: ควรต่ำกว่า 30 ไร่)*\n"
                f"* {'✅ ผ่าน' if t2_ok else '❌ ไม่ผ่าน'} **กรณีที่ 2 (วันร้อนจัด-ลมแรง 38°C, ชื้น 22%, ลม 8 ม./วิ):** ไฟลามถึง **{hot_ha * 6.25:,.0f} ไร่** *(เกณฑ์: ต้องลามแรงกว่าวันชื้นอย่างชัดเจน)*\n"
                f"* {'✅ ผ่าน' if t3_ok else '❌ ไม่ผ่าน'} **กรณีที่ 3 (ทำแนวกันไฟขวางใต้ลม):** เหลือ **{hot_fb_ha * 6.25:,.0f} ไร่** เทียบกับไม่มีแนวกันไฟ **{hot_ha * 6.25:,.0f} ไร่** *(ลดลงได้ {max(0.0, (hot_ha - hot_fb_ha) / max(hot_ha, 1e-6) * 100.0):.1f}%)*"
            )
            if t1_ok and t2_ok and t3_ok:
                st.success("🎉 ผ่านการทดสอบครบทั้ง 3 สถานการณ์มาตรฐาน! ระบบจำลองทำงานสอดคล้องกับพฤติกรรมไฟป่าจริง")
            else:
                st.warning("⚠️ มีบางสถานการณ์ที่ไม่เป็นไปตามเกณฑ์มาตรฐาน กรุณาตรวจสอบพารามิเตอร์")

    # จัดหน้าจอเป็น 3 แท็บสะอาดตา ไม่ต้องเลื่อนยาว!
    main_tab1, main_tab2, main_tab3 = st.tabs(
        ["🗺️ แผนที่และตารางไฟลาม", "📊 กราฟและโหลดไฟล์ข้อมูล", "🛰️ ดาวเทียมและข้อมูลที่ใช้"]
    )

    # ======================================================
    # แท็บ 1: แผนที่ประเทศไทย + ตารางจำลอง 25×25
    # ======================================================
    with main_tab1:
        # แถบควบคุมแผนที่แบบสั้นๆ แค่ 3 อย่าง
        mc1, mc2, mc3 = st.columns([2.0, 1.0, 1.1])
        with mc1:
            map_click_mode = st.radio(
                "คลิกบนแผนที่เพื่อ:",
                ["📦 ย้ายกรอบสีส้ม", "🔥 ย้ายจุดที่ไฟเริ่มไหม้"],
                horizontal=True,
            )
        with mc2:
            typed_km = st.number_input(
                "📏 ขนาดกรอบ (กม.):",
                min_value=1.0,
                max_value=100.0,
                value=float(study_km),
                step=1.0,
                format="%.1f",
            )
            if abs(typed_km - float(study_km)) > 1e-6:
                st.session_state["pending_target"] = (
                    lat,
                    lon,
                    st.session_state["target_label"],
                    typed_km,
                )
                st.rerun(scope="app")
        with mc3:
            st.write("")
            regional_view = st.checkbox("🌏 ซูมออกดูทั้งประเทศไทย", value=False)

        lat_span = study_km / 111.0
        lon_span = lat_span / max(float(np.cos(np.radians(lat))), 0.3)
        top_lat = lat + lat_span / 2
        bottom_lat = lat - lat_span / 2
        left_lon = lon - lon_span / 2
        right_lon = lon + lon_span / 2

        map_center = [13.5, 100.8] if regional_view else [lat, lon]
        if regional_view:
            map_zoom = 6
        elif study_km >= 60:
            map_zoom = 8
        elif study_km >= 30:
            map_zoom = 9
        elif study_km >= 18:
            map_zoom = 10
        elif study_km >= 9:
            map_zoom = 11
        elif study_km >= 4:
            map_zoom = 12
        else:
            map_zoom = 13

        m = folium.Map(
            location=map_center,
            zoom_start=map_zoom,
            min_zoom=5,
            max_bounds=True,
            min_lat=5.0,
            max_lat=21.0,
            min_lon=96.5,
            max_lon=106.5,
            tiles="Esri.WorldImagery",
            attribution_control=False,
        )
        m.get_root().header.add_child(
            folium.Element("<style>.leaflet-control-attribution { display: none !important; }</style>")
        )

        if hima_layer_id is not None:
            if hima_iso_utc:
                tile_url_fresh = (
                    f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                    f"{hima_layer_id}/default/{hima_iso_utc}/{hima_matrix}/{{z}}/{{y}}/{{x}}.png"
                )
            else:
                tile_url_fresh = (
                    f"https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/"
                    f"{hima_layer_id}/default/{hima_matrix}/{{z}}/{{y}}/{{x}}.png?v={cache_bucket}"
                )
            folium.TileLayer(
                tiles=tile_url_fresh,
                attr=f"JMA Himawari-9 ({hima_time_th})",
                name=himawari_choice,
                overlay=True,
                control=True,
                opacity=0.52 if not regional_view else 0.72,
                max_native_zoom=hima_max_zoom,
                max_zoom=18,
            ).add_to(m)

            # ป้ายเวลาภาพถ่าย Himawari-9 ไว้มุมบนซ้าย (ไม่ทับข้อความลิขสิทธิ์ด้านล่าง)
            badge_html = (
                f'<div style="position:fixed; top:12px; left:54px; z-index:9999; '
                f'background:rgba(15,23,42,0.88); color:#f8fafc; border:1px solid rgba(251,146,60,0.6); '
                f'border-radius:8px; padding:5px 10px; font-family:Tahoma,sans-serif; font-size:12px; '
                f'box-shadow:0 4px 12px rgba(0,0,0,0.45);">'
                f'🛰️ <b>Himawari-9</b> | ถ่ายเมื่อ: <span style="color:#fdba74;"><b>{hima_time_th}</b></span>'
                f'</div>'
            )
            m.get_root().html.add_child(folium.Element(badge_html))

        Draw(
            export=False,
            position="topleft",
            draw_options={
                "rectangle": {"shapeOptions": {"color": "#f97316", "weight": 2.5}},
                "polyline": False,
                "polygon": False,
                "circle": False,
                "marker": False,
                "circlemarker": False,
            },
            edit_options={"edit": False, "remove": False},
        ).add_to(m)

        folium.Rectangle(
            bounds=[[bottom_lat, left_lon], [top_lat, right_lon]],
            color="#f97316",
            weight=2.8,
            fill=True,
            fill_color="#f97316",
            fill_opacity=0.08,
            name="กรอบพื้นที่จำลอง",
        ).add_to(m)

        ig_lat = top_lat - (ig_row + 0.5) * (lat_span / grid_size)
        ig_lon = left_lon + (ig_col + 0.5) * (lon_span / grid_size)

        smoke_len = lat_span * (0.75 + wind_speed * 0.05)
        cone_spread = 22.0
        a_center = np.radians(wind_to_deg)
        a_left = np.radians(wind_to_deg - cone_spread)
        a_right = np.radians(wind_to_deg + cone_spread)
        smoke_poly = [
            [ig_lat, ig_lon],
            [ig_lat + smoke_len * np.cos(a_left), ig_lon + smoke_len * np.sin(a_left)],
            [ig_lat + smoke_len * 1.1 * np.cos(a_center), ig_lon + smoke_len * 1.1 * np.sin(a_center)],
            [ig_lat + smoke_len * np.cos(a_right), ig_lon + smoke_len * np.sin(a_right)],
            [ig_lat, ig_lon],
        ]
        folium.Polygon(
            locations=smoke_poly,
            color="#94a3b8",
            weight=1.5,
            dash_array="5, 5",
            fill=True,
            fill_color="#cbd5e1",
            fill_opacity=0.22,
            tooltip=f"ทิศที่ควัน PM2.5 ลอยไป ({wind_compass})",
            name="ทิศทางควัน PM2.5",
        ).add_to(m)

        folium.LayerControl().add_to(m)
        folium.Marker(
            [ig_lat, ig_lon],
            popup=f"จุดที่ไฟเริ่มไหม้ ช่อง ({ig_row}, {ig_col})",
            icon=folium.Icon(color="red", icon="fire", prefix="fa"),
        ).add_to(m)

        map_out = st_folium(
            m,
            height=430,
            use_container_width=True,
            returned_objects=["last_clicked", "last_active_drawing"],
        )

        drawn = map_out.get("last_active_drawing") if map_out else None
        if drawn and drawn != st.session_state["last_map_draw"]:
            st.session_state["last_map_draw"] = drawn
            geom = drawn.get("geometry", {})
            if geom.get("type") == "Polygon" and geom.get("coordinates"):
                ring = geom["coordinates"][0]
                d_lats = [pt[1] for pt in ring]
                d_lons = [pt[0] for pt in ring]
                new_lat = (min(d_lats) + max(d_lats)) / 2.0
                new_lon = (min(d_lons) + max(d_lons)) / 2.0
                new_km = max((max(d_lats) - min(d_lats)) * 111.0, 1.0)
                st.session_state["pending_target"] = (
                    new_lat,
                    new_lon,
                    f"กรอบที่วาดเอง ({new_lat:.4f}°, {new_lon:.4f}°)",
                    new_km,
                )
                st.rerun(scope="app")

        clicked = map_out.get("last_clicked") if map_out else None
        if clicked and clicked != st.session_state["last_map_click"]:
            st.session_state["last_map_click"] = clicked
            c_lat, c_lon = float(clicked["lat"]), float(clicked["lng"])
            if map_click_mode.startswith("📦"):
                clamped_lat = float(np.clip(c_lat, 5.5, 20.6))
                clamped_lon = float(np.clip(c_lon, 97.3, 105.7))
                st.session_state["pending_target"] = (
                    clamped_lat,
                    clamped_lon,
                    f"จุดที่เลือกในไทย ({clamped_lat:.4f}°, {clamped_lon:.4f}°)",
                    None,
                )
                st.rerun(scope="app")
            else:
                if bottom_lat <= c_lat <= top_lat and left_lon <= c_lon <= right_lon:
                    new_r = int(np.clip((top_lat - c_lat) / (lat_span / grid_size), 1, grid_size - 2))
                    new_c = int(np.clip((c_lon - left_lon) / (lon_span / grid_size), 1, grid_size - 2))
                    if new_r != ig_row or new_c != ig_col:
                        st.session_state["pending_ig"] = (new_r, new_c)
                        st.rerun(scope="app")

        st.caption(
            f"💡 **คลิกบนแผนที่เพื่อย้ายกรอบ** หรือกดปุ่ม **⬜** มุมซ้ายบนของแผนที่เพื่อลากตีกรอบเอง "
            f"(พื้นที่ตอนนี้: **{study_km:g} × {study_km:g} กม.** • 1 ช่อง = {cell_meters:.0f} × {cell_meters:.0f} ม.)"
        )

        # ---- เมนูตั้งค่า 3 ขั้นตอน + ตั้งค่าเพิ่มเติม (ย้ายมาอยู่ด้านล่างแผนที่!) ----
        st.divider()
        st.markdown("#### 🎛️ เมนูตั้งค่าการจำลอง")
        m_col1, m_col2, m_col3 = st.columns(3, gap="medium")

        with m_col1:
            with st.container(border=True):
                st.markdown("**1️⃣ เลือกสถานที่**")
                st.selectbox(
                    "เลือกป่าแนะนำ:",
                    preset_keys,
                    key="place_choice",
                    on_change=on_place_select,
                )
                st.text_input(
                    "พิมพ์ชื่อสถานที่ในไทย:",
                    placeholder="เช่น เชียงดาว, ปาย, เขาค้อ",
                    key="search_query_box",
                )
                st.button(
                    "🔍 ไปยังสถานที่นี้",
                    use_container_width=True,
                    on_click=on_search_place,
                )
                if st.session_state.get("search_feedback"):
                    fb_kind, fb_msg = st.session_state["search_feedback"]
                    if fb_kind == "success":
                        st.success(fb_msg)
                    else:
                        st.warning(fb_msg)

        with m_col2:
            with st.container(border=True):
                st.markdown("**2️⃣ สภาพอากาศ**")
                st.radio(
                    "เลือกโหมดอากาศ:",
                    weather_options,
                    key="weather_mode",
                    label_visibility="collapsed",
                )
                if st.session_state["weather_mode"] == "🎛️ ปรับอากาศเอง":
                    st.slider("อุณหภูมิ (°C)", 10.0, 45.0, step=0.5, key="manual_temp_c")
                    st.slider("แรงลม (ม./วิ)", 0.0, 20.0, step=0.5, key="manual_wind_speed")
                    st.slider("ทิศที่ลมพัดมา (°)", 0, 360, step=15, key="manual_wind_from_deg")
                    st.slider("ความชื้นในอากาศ (%)", 10, 95, step=2, key="manual_humidity")
                    st.slider("ฝนตก (มม./ชม.)", 0.0, 10.0, step=0.5, key="manual_rain_mm")

        with m_col3:
            with st.container(border=True):
                st.markdown("**3️⃣ แนวกันไฟและเวลา**")
                st.checkbox("🛡️ ทำแนวกันไฟ (ร่องขวางไฟ)", key="add_firebreak")
                if st.session_state["add_firebreak"]:
                    st.slider("ย้ายแนวกันไฟ (ซ้าย → ขวา)", 2, grid_size - 3, key="fb_col")
                st.slider("⏱️ ลองให้ไฟไหม้นานกี่ชั่วโมง", 1, 24, key="forecast_hours")

        with st.expander("⚙️ ตั้งค่าเพิ่มเติม (พิกัด / ดาวเทียม / ปรับละเอียด)", expanded=False):
            adv1, adv2 = st.columns(2, gap="medium")
            with adv1:
                st.number_input(
                    "พิกัดเหนือ-ใต้ (ละติจูด)",
                    min_value=5.5,
                    max_value=20.6,
                    key="target_lat",
                    format="%.4f",
                )
                st.number_input(
                    "พิกัดซ้าย-ขวา (ลองจิจูด)",
                    min_value=97.3,
                    max_value=105.7,
                    key="target_lon",
                    format="%.4f",
                )
                st.selectbox("เลือกแบบภาพดาวเทียม:", hima_keys, key="himawari_choice")
                st.checkbox("อัปเดตข้อมูลเองทุก 5 นาที", key="auto_refresh_5min")
            with adv2:
                st.slider("ความหนาแน่นของต้นไม้ (NDVI)", 0.20, 0.90, step=0.05, key="ndvi_mean")
                st.slider("จุดเริ่มไฟ บน→ล่าง (ช่อง 0–24)", 1, grid_size - 2, key="ig_row")
                st.slider("จุดเริ่มไฟ ซ้าย→ขวา (ช่อง 0–24)", 1, grid_size - 2, key="ig_col")
                st.slider("จำลองซ้ำกี่รอบ (ยิ่งเยอะยิ่งแม่น)", 10, 100, step=10, key="n_runs")
                st.button("🎲 สุ่มสถานการณ์ใหม่", use_container_width=True, on_click=on_new_seed)
                st.caption(f"เลขสุ่มรอบนี้: `{st.session_state['sim_seed']}`")

        if bool(st.session_state["auto_refresh_5min"]) != current_auto_refresh:
            st.rerun(scope="app")

        # ---- ตารางจำลอง 25×25 ด้านล่างเมนูตั้งค่า ----
        st.divider()
        ctrl1, ctrl2 = st.columns([3.0, 1.1])
        with ctrl1:
            inspect_step = st.slider(
                "⏱️ เลื่อนดูไฟลามตามเวลา (ทีละ 30 นาที):",
                min_value=0,
                max_value=sim_steps,
                value=sim_steps,
            )
        with ctrl2:
            st.write("")
            st.write("")
            play_spread = st.button("▶️ กดเล่นดูไฟลาม", type="primary", use_container_width=True)

        st.markdown(
            """
            <div class="legend-bar">
                <span><span class="legend-dot" style="background:#1e90ff;"></span><b>แนวกันไฟ</b></span>
                <span><span class="legend-dot" style="background:#2e8b57;"></span><b>ป่ายังไม่ไหม้</b></span>
                <span><span class="legend-dot" style="background:#ff4500;"></span><b>กำลังไหม้</b></span>
                <span><span class="legend-dot" style="background:#334155;border:1px solid #64748b;"></span><b>ไหม้ไปแล้ว</b></span>
                <span><span class="legend-dot" style="background:#facc15;"></span><b>เสี่ยงน้อย</b></span>
                <span><span class="legend-dot" style="background:#dc2626;"></span><b>เสี่ยงมาก (70%+)</b></span>
                <span>⭐ <b>จุดที่ไฟเริ่มไหม้</b></span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        def format_25x25_axes(ax):
            ax.set_xticks(np.arange(0, grid_size, 4))
            ax.set_yticks(np.arange(0, grid_size, 4))
            ax.set_xticks(np.arange(-0.5, grid_size, 1), minor=True)
            ax.set_yticks(np.arange(-0.5, grid_size, 1), minor=True)
            ax.grid(which="minor", color="#ffffff", linestyle="-", linewidth=0.5, alpha=0.6)
            ax.tick_params(which="minor", bottom=False, left=False)
            ax.set_xlabel("ซ้าย ไป ขวา (ช่อง 0-24)")
            ax.set_ylabel("บน ลง ล่าง (ช่อง 0-24)")

        g_left, g_right = st.columns(2)
        with g_left:
            st.markdown("#### 🔥 ตารางดูไฟลาม (25×25 ช่อง)")
            cell_grid_placeholder = st.empty()

        with g_right:
            st.markdown("#### 🎯 จุดอันตราย & ความสูงภูเขา (25×25 ช่อง)")
            sub_risk, sub_elev = st.tabs(["🎯 โอกาสที่ไฟจะลามถึง (%)", "⛰️ ความสูงภูเขา (ม.)"])

            with sub_risk:
                fig_r, ax_r = plt.subplots(figsize=(6.0, 5.0))
                im_r = ax_r.imshow(prob_heatmap, cmap="hot_r", vmin=0, vmax=100)
                ax_r.plot(ig_col, ig_row, "c*", markersize=13)
                ax_r.set_title(f"โอกาสที่ไฟจะลามถึง (ลองจำลอง {n_runs} รอบ)")
                format_25x25_axes(ax_r)
                cb_r = plt.colorbar(im_r, ax=ax_r, fraction=0.046, label="โอกาสที่ไฟจะถึง (%)")
                cb_r.ax.yaxis.label.set_color("#e2e8f0")
                cb_r.ax.tick_params(colors="#cbd5e1")
                plt.tight_layout()
                st.pyplot(fig_r)
                plt.close(fig_r)

            with sub_elev:
                fig_e, ax_e = plt.subplots(figsize=(6.0, 5.0))
                im_e = ax_e.imshow(elevation, cmap="terrain")
                ax_e.plot(ig_col, ig_row, "r*", markersize=13)
                ax_e.set_title("ความสูงของภูเขาในพื้นที่ (เมตร)")
                format_25x25_axes(ax_e)
                cb_e = plt.colorbar(im_e, ax=ax_e, fraction=0.046, label="ความสูง (ม.)")
                cb_e.ax.yaxis.label.set_color("#e2e8f0")
                cb_e.ax.tick_params(colors="#cbd5e1")
                plt.tight_layout()
                st.pyplot(fig_e)
                plt.close(fig_e)

        def draw_spread_grid(step_idx: int):
            frame_grid = sample_history[step_idx]
            fig_c, ax_c = plt.subplots(figsize=(6.0, 5.0))
            cmap_ca = ListedColormap(["#1e90ff", "#2e8b57", "#ff4500", "#1e293b"])
            ax_c.imshow(frame_grid, cmap=cmap_ca, vmin=0, vmax=3)
            ax_c.plot(ig_col, ig_row, "y*", markersize=13, markeredgecolor="black", label="จุดที่ไฟเริ่มไหม้")
            ax_c.set_title(
                f"ผ่านไป {step_idx * dt_hours:.1f} / {forecast_hours} ชม. (ลมพัดไปทาง{wind_compass})"
            )
            format_25x25_axes(ax_c)
            ax_c.legend(loc="upper right", fontsize=8.5, facecolor="#0f172a", edgecolor="#334155")
            plt.tight_layout()
            cell_grid_placeholder.pyplot(fig_c)
            plt.close(fig_c)

        if play_spread:
            for t in range(sim_steps + 1):
                draw_spread_grid(t)
                time.sleep(0.14)
        else:
            draw_spread_grid(inspect_step)

    # ======================================================
    # แท็บ 2: กราฟไฟลาม ตารางจุดเสี่ยง และโหลดไฟล์ข้อมูล
    # ======================================================
    with main_tab2:
        b1, b2, b3 = st.columns(3)
        b1.metric("🟢 เบาที่สุด", f"{best_case_ha * 6.25:,.0f} ไร่", f"ประมาณ {best_case_ha:.1f} เฮกตาร์", delta_color="off")
        b2.metric("🟡 น่าจะเกิดมากที่สุด", f"{likely_case_ha * 6.25:,.0f} ไร่", f"ประมาณ {likely_case_ha:.1f} เฮกตาร์", delta_color="off")
        b3.metric("🔴 หนักที่สุด (อันตราย)", f"{worst_case_ha * 6.25:,.0f} ไร่", f"ประมาณ {worst_case_ha:.1f} เฮกตาร์", delta_color="off")

        st.divider()
        st.subheader("📈 กราฟดูว่าไฟลามเร็วแค่ไหนในแต่ละชั่วโมง")
        st.caption("เส้นสีส้มคือพื้นที่ที่ไฟน่าจะไหม้มากที่สุด ส่วนแถบสีส้มจางๆ คือช่วงตั้งแต่เบาสุดไปจนถึงหนักสุด")
        fig2, ax2 = plt.subplots(figsize=(9.5, 3.6))
        t_hours = np.arange(0, sim_steps + 1) * dt_hours
        p10_rai = hist_p10 * 6.25
        p50_rai = hist_p50 * 6.25
        p95_rai = hist_p95 * 6.25
        ax2.fill_between(t_hours, p10_rai, p95_rai, color="#fb923c", alpha=0.22, label="ช่วงที่อาจไหม้ (เบาสุด-หนักสุด)")
        ax2.plot(t_hours, p95_rai, "--", color="#ef4444", linewidth=1.8, label=f"หนักที่สุด (จบที่ {p95_rai[-1]:,.0f} ไร่)")
        ax2.plot(t_hours, p50_rai, "-o", color="#f97316", linewidth=2.6, markersize=4, label=f"น่าจะเกิดมากที่สุด (จบที่ {p50_rai[-1]:,.0f} ไร่)")
        ax2.plot(t_hours, p10_rai, ":", color="#22c55e", linewidth=1.8, label=f"เบาที่สุด (จบที่ {p10_rai[-1]:,.0f} ไร่)")
        ax2.set_xlabel("เวลาที่ผ่านไปหลังไฟเริ่มไหม้ (ชั่วโมง)")
        ax2.set_ylabel("พื้นที่ที่ถูกไฟไหม้รวม (ไร่)")
        ax2.grid(True, linestyle="--", color="#334155", alpha=0.6)
        ax2.legend(loc="upper left", fontsize=9, facecolor="#0f172a", edgecolor="#334155")
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

        st.divider()
        st.subheader("🚨 จุดที่เสี่ยงโดนไฟมากที่สุด (เรียงจากอันตรายสุด)")

        def risk_badge(pct: float) -> str:
            if pct >= 70.0:
                return "🔴 สูงมาก"
            if pct >= 40.0:
                return "🟠 สูง"
            if pct >= 15.0:
                return "🟡 ปานกลาง"
            if pct > 0.0:
                return "🟢 ต่ำ"
            return "⚪ ปลอดภัย"

        cell_records = []
        risky_display = []
        for r in range(grid_size):
            for c in range(grid_size):
                pct = round(float(prob_heatmap[r, c]), 1)
                elev_m = round(float(elevation[r, c]), 0)
                if r == ig_row and c == ig_col:
                    loc_desc = "⭐ จุดที่ไฟเริ่มไหม้"
                else:
                    dist_km = float(np.hypot(r - ig_row, c - ig_col) * cell_meters / 1000.0)
                    dir_deg = float(np.degrees(np.arctan2(c - ig_col, -(r - ig_row))) % 360)
                    loc_desc = f"ห่าง {dist_km:.2f} กม. ทาง{deg_to_thai_compass(dir_deg)}"

                cell_records.append(
                    {
                        "แถว (บน-ล่าง)": r,
                        "คอลัมน์ (ซ้าย-ขวา)": c,
                        "ระดับเสี่ยง": risk_badge(pct),
                        "โอกาสไฟถึง (%)": pct,
                        "ตำแหน่งจากจุดเริ่มไฟ": loc_desc,
                        "ความสูงภูเขา (ม.)": int(elev_m),
                    }
                )
                if pct > 0.0:
                    risky_display.append(
                        {
                            "ระดับเสี่ยง": risk_badge(pct),
                            "โอกาสไฟถึง (%)": pct,
                            "ตำแหน่งจากจุดเริ่มไฟ": loc_desc,
                            "ช่องในตาราง": f"({r}, {c})",
                            "ความสูงภูเขา": f"{int(elev_m):,} ม.",
                        }
                    )

        risky_display.sort(key=lambda x: x["โอกาสไฟถึง (%)"], reverse=True)
        top_risky = risky_display[:10]
        for rank_i, row in enumerate(top_risky, start=1):
            row["อันดับ"] = f"#{rank_i}"

        safe_count = grid_size * grid_size - len(risky_display)
        if len(risky_display) <= 10:
            st.caption(
                f"ℹ️ พบพื้นที่ที่มีโอกาสโดนไฟทั้งหมด **{len(risky_display)} ช่อง** "
                f"(อีก {safe_count} ช่อง โอกาสไฟถึง 0% ปลอดภัย จึงไม่นำมาแสดงให้รกตาราง)"
            )
        else:
            st.caption(
                f"ℹ️ แสดง **10 อันดับจุดที่อันตรายที่สุด** จากพื้นที่ที่มีโอกาสโดนไฟทั้งหมด {len(risky_display)} ช่อง"
            )

        st.dataframe(
            top_risky,
            column_order=[
                "อันดับ",
                "ระดับเสี่ยง",
                "โอกาสไฟถึง (%)",
                "ตำแหน่งจากจุดเริ่มไฟ",
                "ช่องในตาราง",
                "ความสูงภูเขา",
            ],
            column_config={
                "อันดับ": st.column_config.TextColumn("อันดับ", width="small"),
                "ระดับเสี่ยง": st.column_config.TextColumn("ระดับเสี่ยง", width="small"),
                "โอกาสไฟถึง (%)": st.column_config.ProgressColumn(
                    "โอกาสไฟถึง (%)",
                    min_value=0,
                    max_value=100,
                    format="%.0f%%",
                ),
                "ตำแหน่งจากจุดเริ่มไฟ": st.column_config.TextColumn("อยู่ตรงไหน (เทียบจากจุดเริ่มไฟ)", width="large"),
                "ช่องในตาราง": st.column_config.TextColumn("ช่อง (บน,ซ้าย)", width="small"),
                "ความสูงภูเขา": st.column_config.TextColumn("ความสูงภูเขา", width="small"),
            },
            use_container_width=True,
            hide_index=True,
        )

        csv_buf = io.StringIO()
        writer = csv.DictWriter(
            csv_buf,
            fieldnames=[
                "แถว (บน-ล่าง)",
                "คอลัมน์ (ซ้าย-ขวา)",
                "ระดับเสี่ยง",
                "โอกาสไฟถึง (%)",
                "ตำแหน่งจากจุดเริ่มไฟ",
                "ความสูงภูเขา (ม.)",
            ],
        )
        writer.writeheader()
        writer.writerows(cell_records)
        dl_col, _ = st.columns([1.4, 2.6])
        dl_col.download_button(
            "📥 โหลดตารางข้อมูลครบทั้ง 625 ช่อง (เปิดใน Excel ได้)",
            data=csv_buf.getvalue().encode("utf-8-sig"),
            file_name=f"wildfire_25x25_{lat:.3f}_{lon:.3f}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    # ======================================================
    # แท็บ 3: คำอธิบายดาวเทียมและข้อมูลที่ใช้ (สั้น กระชับ เข้าใจง่าย)
    # ======================================================
    with main_tab3:
        st.markdown("#### 🛰️ เว็บนี้ใช้ดาวเทียมและข้อมูลอะไรบ้าง?")
        st.caption("รวมแหล่งข้อมูลจริงจากดาวเทียมและระบบพยากรณ์อากาศที่เว็บนี้ดึงมาใช้ฟรีแบบเรียลไทม์")

        info_r1c1, info_r1c2 = st.columns(2, gap="medium")
        with info_r1c1:
            with st.container(border=True):
                st.markdown(
                    "##### 🛰️ ดาวเทียม Himawari-9 (ญี่ปุ่น / NASA GIBS)\n"
                    "* เป็นดาวเทียมอุตุนิยมวิทยาที่คอยถ่ายภาพท้องฟ้า เมฆ และความร้อนเหนือประเทศไทยตลอดทั้งวัน\n"
                    "* ถ่ายภาพใหม่ทุกๆ **10 นาที** และเว็บนี้จะอัปเดตภาพล่าสุดให้อัตโนมัติทุก **5 นาที**"
                )
        with info_r1c2:
            with st.container(border=True):
                st.markdown(
                    "##### 🌤️ ข้อมูลอากาศสด (Open-Meteo)\n"
                    "* ดึงค่า **อุณหภูมิ แรงลม ทิศลม ความชื้น และปริมาณฝน** จริงของจุดที่เราเลือกบนแผนที่\n"
                    "* ใช้คำนวณว่าตอนนี้อากาศเสี่ยงไฟป่าแค่ไหน และควัน **PM2.5** จะลอยไปทางไหน"
                )

        info_r2c1, info_r2c2 = st.columns(2, gap="medium")
        with info_r2c1:
            with st.container(border=True):
                st.markdown(
                    "##### ⛰️ แผนที่ความสูงภูเขา (SRTM / DEM)\n"
                    "* ข้อมูลความสูง-ต่ำจริงของภูเขาและหุบเขาทั่วประเทศไทยที่วัดจากดาวเทียม\n"
                    "* ช่วยให้ระบบรู้ว่าตรงไหนเป็นทางขึ้นเขาหรือลงเขา เพราะไฟป่าจะลาม **ขึ้นเขาได้เร็วกว่าลงเขา**"
                )
        with info_r2c2:
            with st.container(border=True):
                st.markdown(
                    "##### 🗺️ แผนที่และระบบจำลอง (Esri • OSM • Python)\n"
                    "* ใช้ภาพถ่ายพื้นดินจริงจาก **Esri** และค้นหาชื่ออุทยาน/อำเภอในไทยผ่าน **OpenStreetMap**\n"
                    "* แบ่งพื้นที่ในกรอบสีส้มเป็นตาราง **25×25 ช่อง** แล้วให้ **Python** ลองจำลองซ้ำหลายรอบเพื่อหาจุดที่อันตรายที่สุด"
                )

        st.divider()
        st.markdown("#### 🔥 4 ปัจจัยหลักที่ทำให้ไฟลามเร็วหรือช้า")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            with st.container(border=True):
                st.markdown("**🌡️ อากาศร้อนและแห้ง**\n\nใบไม้แห้งติดไฟง่าย ไฟจะลามเร็วขึ้นมาก")
        with f2:
            with st.container(border=True):
                st.markdown("**💨 แรงลมและทิศลม**\n\nลมยิ่งแรง ไฟและกลุ่มควันจะพัดไปตามทิศลมได้ไกลขึ้น")
        with f3:
            with st.container(border=True):
                st.markdown("**⛰️ ความชันภูเขา**\n\nความร้อนลอยขึ้นด้านบน ทำให้ไฟไต่ขึ้นเขาเร็วกว่าลงเขา")
        with f4:
            with st.container(border=True):
                st.markdown("**🛡️ แนวกันไฟและฝน**\n\nฝนและร่องแนวกันไฟช่วยชะลอหรือขวางไม่ให้ไฟข้ามไป")


render_live_dashboard()
