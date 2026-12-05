import io
import re
import csv
import time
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
# ตั้งค่าหน้าเว็บและธีมสีเข้มสไตล์ศูนย์ควบคุมภัยพิบัติ
# ==========================================================
st.set_page_config(
    page_title="ระบบจำลองการลุกลามของไฟป่าประเทศไทยแบบเรียลไทม์",
    page_icon="🔥",
    layout="wide",
)

# ตั้งค่าฟอนต์ภาษาไทยและสีเข้มให้กราฟ Matplotlib แสดงผลภาษาไทยได้คมชัด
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

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 3.8rem !important;
        padding-bottom: 2rem;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0f172a 0%, #431407 58%, #9a3412 100%);
        border: 1px solid rgba(251, 146, 60, 0.35);
        border-radius: 16px;
        padding: 1.35rem 1.6rem;
        margin-top: 0.4rem;
        margin-bottom: 1.1rem;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
    }
    .hero-badge {
        display: inline-block;
        background: rgba(249, 115, 22, 0.2);
        border: 1px solid rgba(251, 146, 60, 0.55);
        color: #fdba74;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        padding: 0.24rem 0.75rem;
        border-radius: 999px;
        margin-bottom: 0.55rem;
    }
    .hero-title {
        font-size: 1.95rem;
        font-weight: 800;
        color: #ffffff;
        margin: 0.1rem 0 0.4rem 0;
        line-height: 1.25;
    }
    .hero-sub {
        color: #e2e8f0;
        font-size: 0.94rem;
        margin: 0;
        line-height: 1.5;
    }
    div[data-testid="stMetric"] {
        background: rgba(17, 24, 39, 0.92);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 0.85rem 1rem;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
    }
    div[data-testid="stMetric"] label {
        color: #94a3b8 !important;
        font-size: 0.85rem !important;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.6rem !important;
        line-height: 1.25 !important;
    }
    div[data-testid="stMetricDelta"] {
        font-size: 0.84rem !important;
    }
    div[data-testid="stMetricDelta"] svg {
        display: none !important;
    }
    button[kind="primary"] {
        background: linear-gradient(90deg, #ea580c, #dc2626) !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        box-shadow: 0 4px 14px rgba(234, 88, 12, 0.35) !important;
    }
    .legend-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 0.8rem;
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 10px;
        padding: 0.6rem 0.95rem;
        margin: 0.4rem 0 0.85rem 0;
        font-size: 0.86rem;
        color: #e2e8f0;
    }
    .legend-dot {
        display: inline-block;
        width: 11px;
        height: 11px;
        border-radius: 3px;
        margin-right: 5px;
        vertical-align: middle;
    }
    .sdg-card {
        background: rgba(15, 23, 42, 0.85);
        border: 1px solid rgba(148, 163, 184, 0.22);
        border-radius: 12px;
        padding: 0.95rem 1rem;
        height: 100%;
    }
    </style>
    <div class="hero-banner">
        <div class="hero-badge">🛰️ ดาวเทียม HIMAWARI-9 &bull; ความสูงภูมิประเทศ SRTM DEM &bull; เซลลูลาร์ออโตมาตา 25×25</div>
        <div class="hero-title">🔥 ระบบจำลองการลุกลามของไฟป่าประเทศไทยแบบเรียลไทม์</div>
        <p class="hero-sub">
            <strong>แอปพลิเคชันและอัลกอริทึมประมวลผลข้อมูลดาวเทียมแบบเรียลไทม์เพื่อจำลองการลุกลามของไฟป่าด้วยตัวแบบคณิตศาสตร์สโตแคสติกเซลลูลาร์ออโตมาตา</strong>
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ==========================================================
# 1. พื้นที่ป่าสำคัญในประเทศไทย และฟังก์ชันดึงข้อมูลเรียลไทม์
# ==========================================================
PRESET_PLACES = {
    "อุทยานแห่งชาติดอยสุเทพ-ปุย (เชียงใหม่)": (18.8048, 98.9215),
    "อุทยานแห่งชาติดอยอินทนนท์ (เชียงใหม่)": (18.5885, 98.4875),
    "ป่าสงวนแม่ฮ่องสอน (แม่ฮ่องสอน)": (19.3020, 97.9654),
    "อุทยานแห่งชาติเขาใหญ่ (นครราชสีมา)": (14.4392, 101.3722),
    "อุทยานแห่งชาติภูกระดึง (เลย)": (16.8833, 101.7833),
    "เขตรักษาพันธุ์สัตว์ป่าห้วยขาแข้ง (อุทัยธานี)": (15.6050, 99.3220),
    "กำหนดพิกัด GPS เอง (ภายในประเทศไทย)": None,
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
            th_label = (
                f"{dt_th.strftime('%d/%m/%Y')} เวลา {dt_th.strftime('%H:%M')} น. "
                f"({dt_utc.strftime('%H:%M')} UTC)"
            )
            return latest_utc_str, th_label
    except Exception:
        pass
    return None, "อัปเดตอัตโนมัติ (ไม่สามารถอ่านเวลาภาพจาก GIBS ได้)"


@st.cache_data(ttl=300)
def fetch_live_weather(lat: float, lon: float):
    """ดึงสภาพอากาศเรียลไทม์ (ความเร็วลม ทิศทางลม อุณหภูมิ ความชื้น ปริมาณฝน) จาก Open-Meteo API"""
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
    """ดึงข้อมูลความสูงภูมิประเทศ 3 มิติ (DEM) รอบพิกัดเป้าหมาย และปรับขนาดเป็นตาราง 25×25"""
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
# เมนูนำทางด้านซ้าย (หน้าแรก / จำลองไฟป่า / วิธีใช้งาน)
# ==========================================================
NAV_OPTIONS = ["🏠 หน้าแรก", "🔥 จำลองไฟป่า", "📖 วิธีใช้งาน"]
if st.session_state.get("nav_page") not in NAV_OPTIONS:
    st.session_state["nav_page"] = "🏠 หน้าแรก"


def navigate_to(page_name: str):
    st.session_state["nav_page"] = page_name


st.sidebar.title("🧭 เมนูหลัก")
nav_page = st.sidebar.radio(
    "เลือกหน้า",
    NAV_OPTIONS,
    key="nav_page",
    label_visibility="collapsed",
)
st.sidebar.divider()


# ==========================================================
# หน้าแรก (OPENING PAGE)
# ==========================================================
if nav_page == "🏠 หน้าแรก":
    st.markdown("---")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("🛰️ ดาวเทียมหลัก", "Himawari-9", "อัปเดตทุก 10 นาที (ซิงก์ทุก 5 นาที)", delta_color="off")
    s2.metric("🌬️ สภาพอากาศสด", "Open-Meteo", "ลม อุณหภูมิ ความชื้นเรียลไทม์", delta_color="off")
    s3.metric("⛰️ ภูมิประเทศ 3 มิติ", "SRTM DEM", "ตาราง 25×25 (ปรับขนาด 1–100 กม.)", delta_color="off")
    s4.metric("🎲 อัลกอริทึมคณิตศาสตร์", "สโตแคสติก CA", "แผนที่ความเสี่ยงมอนติคาร์โล", delta_color="off")

    st.markdown("")
    c_left, c_right = st.columns([1.35, 1.0])
    with c_left:
        st.subheader("🌏 ระบบพยากรณ์และจำลองการลุกลามของไฟป่าแบบเรียลไทม์")
        st.write(
            "ยินดีต้อนรับสู่โครงงานคณิตศาสตร์และวิทยาการคอมพิวเตอร์ระดับมัธยมศึกษาตอนปลาย "
            "ที่ผสานข้อมูลดาวเทียมและสภาพอากาศจริงเข้ากับอัลกอริทึม **สโตแคสติกเซลลูลาร์ออโตมาตาขนาด 25×25** "
            "เพื่อจำลองการลุกลามของไฟป่าในประเทศไทยแบบเรียลไทม์"
        )
        st.markdown(
            """
            **ขั้นตอนการทำงานของระบบ (4 ขั้นตอนหลัก):**
            1. **การหลอมรวมข้อมูลดาวเทียมและสภาพอากาศ:** รวมภาพดาวเทียม **Himawari-9**, ความสูงภูเขา **SRTM DEM**, และข้อมูลลม/ความชื้นสดจาก **Open-Meteo**
            2. **ตารางคณิตศาสตร์ 25×25 ช่อง:** ปรับขนาดพื้นที่ศึกษาได้ตั้งแต่ $1\\text{–}100\\text{ กม.}$ คำนวณความชันภูเขาด้วยตรีโกณมิติ ($\\arctan$) และทิศทางเวกเตอร์ลม ($\\cos\\phi$)
            3. **การจำลองมอนติคาร์โล (Monte Carlo):** จำลองซ้ำหลายสิบรอบเพื่อสร้างแผนที่ความเสี่ยงทั้งกรณี **ต่ำสุด / คาดการณ์ปานกลาง / รุนแรงที่สุด**
            4. **การวางแผนแนวกันไฟและเตือนภัย PM2.5:** ทดสอบการสกัดไฟด้วยแนวกันไฟ และคาดการณ์ทิศทางกลุ่มควันพิษ PM2.5 ตามทิศทางลม
            """
        )
        b1, b2 = st.columns(2)
        b1.button(
            "🚀 เริ่มจำลองไฟป่า",
            type="primary",
            use_container_width=True,
            on_click=navigate_to,
            args=("🔥 จำลองไฟป่า",),
        )
        b2.button(
            "📖 วิธีใช้งานแอป",
            use_container_width=True,
            on_click=navigate_to,
            args=("📖 วิธีใช้งาน",),
        )

    with c_right:
        st.subheader("📡 สภาพอากาศพื้นที่ป่าสำคัญในไทย (เรียลไทม์)")
        thai_spots = [
            ("ดอยสุเทพ-ปุย (เชียงใหม่)", 18.8048, 98.9215),
            ("เขาใหญ่ (นครราชสีมา)", 14.4392, 101.3722),
            ("ป่าสงวนแม่ฮ่องสอน", 19.3020, 97.9654),
        ]
        live_rows = []
        for name, t_lat, t_lon in thai_spots:
            w = fetch_live_weather(t_lat, t_lon)
            danger = (
                "🔴 สูง"
                if w["humidity"] < 45 and w["wind_speed"] >= 4
                else ("🟡 ปานกลาง" if w["humidity"] < 65 else "🟢 ต่ำ")
            )
            live_rows.append(
                {
                    "พื้นที่ป่า": name,
                    "อุณหภูมิ (°C)": f"{w['temp_c']:.1f}",
                    "ลม (ม./วิ)": f"{w['wind_speed']:.1f}",
                    "ความชื้น": f"{w['humidity']:.0f}%",
                    "ความเสี่ยงไฟ": danger,
                }
            )
        st.dataframe(live_rows, use_container_width=True, hide_index=True)

        st.info(
            "### 📐 แกนหลักทางคณิตศาสตร์และคอมพิวเตอร์\n"
            "* **เมทริกซ์กริด 25×25 ช่อง** (ปรับพื้นที่ศึกษาได้ $1\\text{–}100\\text{ กม.}$)\n"
            "* **สโตแคสติกเซลลูลาร์ออโตมาตา** (Alexandridis et al., 2008)\n"
            "* **การจำลองมอนติคาร์โล** และการประเมินประสิทธิภาพแนวกันไฟ"
        )

    st.markdown("### 🌍 เป้าหมายการพัฒนาที่ยั่งยืน (UN SDGs)")
    g1, g2, g3, g4 = st.columns(4)
    g1.markdown(
        '<div class="sdg-card"><strong>🌍 SDG 13: รับมือการเปลี่ยนแปลงสภาพภูมิอากาศ</strong><br/><span style="color:#cbd5e1;font-size:0.87rem;">สร้างระบบเตือนภัยไฟป่าจากดาวเทียมที่ทุกคนเข้าถึงได้ฟรี</span></div>',
        unsafe_allow_html=True,
    )
    g2.markdown(
        '<div class="sdg-card"><strong>🌲 SDG 15: ระบบนิเวศบนบก</strong><br/><span style="color:#cbd5e1;font-size:0.87rem;">ช่วยวางแผนแนวกันไฟเพื่อปกป้องผืนป่าและสัตว์ป่า</span></div>',
        unsafe_allow_html=True,
    )
    g3.markdown(
        '<div class="sdg-card"><strong>🏘️ SDG 11: เมืองและชุมชนยั่งยืน</strong><br/><span style="color:#cbd5e1;font-size:0.87rem;">แจ้งเตือนชุมชนและเส้นทางอพยพล่วงหน้าก่อนไฟลุกลาม</span></div>',
        unsafe_allow_html=True,
    )
    g4.markdown(
        '<div class="sdg-card"><strong>🏥 SDG 3: สุขภาพและความเป็นอยู่ที่ดี</strong><br/><span style="color:#cbd5e1;font-size:0.87rem;">คาดการณ์ทิศทางฝุ่นควันพิษ PM2.5 เพื่อให้ประชาชนป้องกันตนเอง</span></div>',
        unsafe_allow_html=True,
    )
    st.stop()


# ==========================================================
# หน้าวิธีใช้งาน (HOW TO USE PAGE)
# ==========================================================
if nav_page == "📖 วิธีใช้งาน":
    st.header("📖 คู่มือวิธีใช้งานระบบจำลองไฟป่า")
    st.write("ทำตาม **4 ขั้นตอนง่ายๆ** เพื่อเริ่มจำลองการลุกลามของไฟป่าในประเทศไทย:")

    step1, step2 = st.columns(2)
    with step1:
        st.markdown(
            """
            #### 1. เลือกพื้นที่ศึกษาและดาวเทียม Himawari-9
            * เลือกพื้นที่ป่าจากรายการในประเทศไทย หรือพิมพ์ชื่อสถานที่ในช่อง **ค้นหาสถานที่ในไทย** (เช่น *ดอยอินทนนท์*, *เชียงดาว*, *ภูกระดึง*)
            * พิมพ์ขนาดพื้นที่ศึกษาที่ต้องการลงในช่อง **พิมพ์ขนาดพื้นที่ศึกษา (กม.)** (ตั้งแต่ $1\\text{–}100\\text{ กม.}$)
            * ย้ายกรอบสีส้มได้ง่ายๆ โดย **คลิกตรงไหนก็ได้บนแผนที่**, กดปุ่มลูกศร **⬅️⬆️⬇️➡️**, หรือกดไอคอนสี่เหลี่ยม **⬜ มุมซ้ายบนของแผนที่** เพื่อลากวาดกรอบเองได้เลย!

            #### 2. สภาพอากาศจริง หรือ ทดลองปรับค่าเอง
            * โดยค่าเริ่มต้น ระบบจะดึง **ความเร็วลม ทิศทางลม อุณหภูมิ และความชื้นแบบเรียลไทม์** จาก Open-Meteo และอัปเดตอัตโนมัติทุก 5 นาที
            * หากต้องการทดลองตั้งค่าเอง (เช่น จำลองพายุลมแรง) ให้เอาเครื่องหมายถูกออกจากช่อง **ใช้ข้อมูลสภาพอากาศเรียลไทม์**
            """
        )

    with step2:
        st.markdown(
            """
            #### 3. ตั้งจุดเกิดไฟและแนวกันไฟบนตาราง 25×25
            * เลื่อนแถบ **แถว/คอลัมน์จุดเกิดไฟ (0–24)** หรือเปลี่ยนโหมดคลิกแผนที่เป็น **🔥 ย้ายจุดเกิดไฟ** แล้วคลิกภายในกรอบสีส้ม
            * เปิด/ปิด **วางแนวกันไฟ (Firebreak)** และเลื่อนตำแหน่งคอลัมน์ เพื่อดูว่าระบบช่วยลดพื้นที่ป่าเสียหายได้กี่เปอร์เซ็นต์
            * กดปุ่ม **▶️ เล่นแอนิเมชันการลุกลาม** เพื่อดูไฟลุกลามทีละช่วงเวลาบนตาราง 25×25 ด้านล่างแผนที่!

            #### 4. ความหมายของสีบนตารางจำลอง
            * 🟦 **สีฟ้า:** แนวกันไฟ / พื้นที่ไม่ติดไฟ
            * 🟩 **สีเขียว:** ป่าไม้ที่ปลอดภัย (ยังไม่ติดไฟ)
            * 🟧 **สีส้มสด:** ช่องที่กำลังเกิดไฟไหม้
            * ⬛ **สีเทาเข้ม/ดำ:** พื้นที่ที่เผาไหม้หมดแล้ว
            * 🟨🟧🟥 **เหลือง / ส้ม / แดง (แผนที่ความเสี่ยง):** โอกาสการเกิดไฟไหม้ $1\\%\\text{–}100\\%$ จากการสุ่มมอนติคาร์โล
            """
        )

    st.divider()
    st.button(
        "🚀 ไปที่หน้าจำลองไฟป่าเลย",
        type="primary",
        on_click=navigate_to,
        args=("🔥 จำลองไฟป่า",),
    )
    st.stop()


# ==========================================================
# แถบควบคุมด้านซ้าย (แสดงเฉพาะหน้าจำลองไฟป่า)
# ==========================================================
preset_keys = list(PRESET_PLACES.keys())
if "target_lat" not in st.session_state:
    st.session_state["target_lat"] = 18.8048
if "target_lon" not in st.session_state:
    st.session_state["target_lon"] = 98.9215
if "target_label" not in st.session_state:
    st.session_state["target_label"] = preset_keys[0]
if "study_km" not in st.session_state:
    st.session_state["study_km"] = 6.0
if "pending_target" in st.session_state and st.session_state["pending_target"] is not None:
    p_lat, p_lon, p_lbl, p_km = st.session_state["pending_target"]
    st.session_state["target_lat"] = float(np.clip(p_lat, 5.5, 20.6))
    st.session_state["target_lon"] = float(np.clip(p_lon, 97.3, 105.7))
    st.session_state["target_label"] = p_lbl
    if p_km is not None:
        st.session_state["study_km"] = float(np.clip(round(p_km, 1), 1.0, 100.0))
    st.session_state["pending_target"] = None
if st.session_state.get("last_preset") not in preset_keys:
    st.session_state["last_preset"] = preset_keys[0]
if "ig_row" not in st.session_state:
    st.session_state["ig_row"] = 12
if "ig_col" not in st.session_state:
    st.session_state["ig_col"] = 8
if "pending_ig" in st.session_state and st.session_state["pending_ig"] is not None:
    st.session_state["ig_row"], st.session_state["ig_col"] = st.session_state["pending_ig"]
    st.session_state["pending_ig"] = None
if "last_map_click" not in st.session_state:
    st.session_state["last_map_click"] = None
if "last_map_draw" not in st.session_state:
    st.session_state["last_map_draw"] = None

st.sidebar.header("🛰️ 1. เลือกพื้นที่ในไทยและดาวเทียม")
place_choice = st.sidebar.selectbox("เลือกพื้นที่ป่าแนะนำในประเทศไทย:", preset_keys)
if place_choice != st.session_state["last_preset"]:
    st.session_state["last_preset"] = place_choice
    if PRESET_PLACES[place_choice] is not None:
        st.session_state["target_lat"], st.session_state["target_lon"] = PRESET_PLACES[place_choice]
        st.session_state["target_label"] = place_choice

search_query = st.sidebar.text_input(
    "🔍 หรือค้นหาสถานที่ใดก็ได้ในไทย:",
    placeholder="เช่น ดอยอินทนนท์, เชียงดาว, ภูกระดึง",
)
if st.sidebar.button("📍 ย้ายพื้นที่ศึกษาไปยังจุดที่ค้นหา", use_container_width=True):
    if search_query.strip():
        found = search_place_coordinates(search_query.strip())
        if found is not None:
            st.session_state["target_lat"], st.session_state["target_lon"], disp = found
            st.session_state["target_label"] = disp.split(",")[0]
            st.sidebar.success(f"พบสถานที่: {st.session_state['target_label']}")
        else:
            st.sidebar.warning("ไม่พบสถานที่นี้ในประเทศไทย ลองพิมพ์ชื่อจังหวัดหรืออุทยานอื่น")

lat = st.sidebar.number_input(
    "ละติจูด (°เหนือ, ประเทศไทย)", min_value=5.5, max_value=20.6, key="target_lat", format="%.4f"
)
lon = st.sidebar.number_input(
    "ลองจิจูด (°ตะวันออก, ประเทศไทย)", min_value=97.3, max_value=105.7, key="target_lon", format="%.4f"
)
study_km = st.sidebar.number_input(
    "📏 ขนาดพื้นที่ศึกษา (กม. × กม.)",
    min_value=1.0,
    max_value=100.0,
    step=1.0,
    format="%.1f",
    key="study_km",
)

HIMAWARI_LAYERS = {
    "ดาวเทียม Himawari-9 แสงปกติ (Band 3 — อัปเดตทุก 10 นาที)": (
        "Himawari_AHI_Band3_Red_Visible_1km",
        "GoogleMapsCompatible_Level7",
        7,
    ),
    "ดาวเทียม Himawari-9 อินฟราเรดความร้อน (Band 13)": (
        "Himawari_AHI_Band13_Clean_Infrared",
        "GoogleMapsCompatible_Level6",
        6,
    ),
    "ดาวเทียม Himawari-9 มวลอากาศ (Air Mass RGB)": (
        "Himawari_AHI_Air_Mass",
        "GoogleMapsCompatible_Level6",
        6,
    ),
    "แสดงเฉพาะภาพถ่ายดาวเทียมพื้นดินความละเอียดสูง": None,
}

himawari_choice = st.sidebar.selectbox(
    "ชั้นข้อมูลภาพดาวเทียม (Himawari-9):",
    list(HIMAWARI_LAYERS.keys()),
)
regional_view = st.sidebar.checkbox(
    "ซูมออกดูภาพรวมประเทศไทย (Himawari-9)",
    value=False,
)
auto_refresh_5min = st.sidebar.checkbox(
    "🔄 อัปเดต Himawari-9 และอากาศอัตโนมัติ (ทุก 5 นาที)",
    value=True,
)

st.sidebar.header("🌬️ 2. สภาพอากาศและเชื้อเพลิงป่า")
weather_mode = st.sidebar.radio(
    "แหล่งข้อมูลสภาพอากาศ:",
    [
        "📡 อากาศจริงวันนี้ (Open-Meteo)",
        "🔥 จำลองฤดูแล้งวิกฤต (38°C, ชื้น 22%, ลมแรง)",
        "🎛️ ปรับค่าสภาพอากาศเอง",
    ],
)

if weather_mode == "🎛️ ปรับค่าสภาพอากาศเอง":
    manual_temp_c = st.sidebar.slider("อุณหภูมิอากาศ (°C)", 10.0, 45.0, 34.0, 0.5)
    manual_wind_speed = st.sidebar.slider("ความเร็วลม (เมตร/วินาที)", 0.0, 20.0, 6.0, 0.5)
    manual_wind_from_deg = st.sidebar.slider("ทิศที่ลมพัดมา (องศา)", 0, 360, 225, 15)
    manual_humidity = st.sidebar.slider("ความชื้นสัมพัทธ์ (%)", 10, 95, 32, 2)
    manual_rain_mm = st.sidebar.slider("ปริมาณฝน (มม./ชม.)", 0.0, 10.0, 0.0, 0.5)
else:
    manual_temp_c = None
    manual_wind_speed = None
    manual_wind_from_deg = None
    manual_humidity = None
    manual_rain_mm = None

ndvi_mean = st.sidebar.slider("ความหนาแน่นพืชพรรณจากดาวเทียม (NDVI)", 0.20, 0.90, 0.65, 0.05)

st.sidebar.header("🚒 3. จุดเกิดไฟและแนวกันไฟ (25×25)")
grid_size = 25
ig_row = st.sidebar.slider("แถวจุดเกิดไฟ (0–24, เหนือ→ใต้)", 1, grid_size - 2, key="ig_row")
ig_col = st.sidebar.slider("คอลัมน์จุดเกิดไฟ (0–24, ตะวันตก→ออก)", 1, grid_size - 2, key="ig_col")
st.sidebar.caption("💡 เคล็ดลับ: เปลี่ยนโหมดบนแผนที่เป็น 'ย้ายจุดเกิดไฟ' แล้วคลิกภายในกรอบสีส้มได้เช่นกัน")

add_firebreak = st.sidebar.checkbox("วางแนวกันไฟสกัดกั้น (Firebreak)", value=True)
fb_col = st.sidebar.slider("ตำแหน่งคอลัมน์แนวกันไฟ (0–24)", 2, grid_size - 3, 16)

st.sidebar.header("🎲 4. ค่าพารามิเตอร์การจำลอง")
forecast_hours = st.sidebar.slider("ระยะเวลาพยากรณ์ล่วงหน้า (ชั่วโมง)", 1, 24, 6)
dt_hours = 0.5  # 1 ขั้นเวลา = 30 นาที
sim_steps = int(forecast_hours / dt_hours)
n_runs = st.sidebar.slider("จำนวนรอบการสุ่มมอนติคาร์โล (รอบ)", 10, 100, 30, 10)

if "sim_seed" not in st.session_state:
    st.session_state["sim_seed"] = 42
if st.sidebar.button("🎲 สุ่มสถานการณ์ใหม่ (เปลี่ยน Seed)"):
    st.session_state["sim_seed"] += 1
st.sidebar.caption(f"รหัสการสุ่มปัจจุบัน (Seed): `{st.session_state['sim_seed']}` (ล็อกผลให้คงที่จนกว่าจะกดสุ่มใหม่)")

# ==========================================================
# สร้างข้อมูลกริด 25×25 (DEM + NDVI + แนวกันไฟ)
# ==========================================================
cell_meters = (study_km * 1000.0) / grid_size
cell_area_ha = (cell_meters ** 2) / 10000.0
elevation, dem_online = fetch_real_elevation_grid(
    lat, lon, study_km=study_km, grid_size=grid_size
)

rng = np.random.default_rng(seed=int(abs(lat * 1000 + lon * 1000)))
ndvi_grid = np.clip(ndvi_mean + 0.12 * rng.standard_normal((grid_size, grid_size)), 0.1, 0.95)

# สถานะช่องกริด: 0 = แนวกันไฟ/ไม่ติดไฟ, 1 = ป่าไม้, 2 = กำลังไหม้, 3 = มอดดับแล้ว
base_map = np.ones((grid_size, grid_size), dtype=int)
if add_firebreak:
    for r in range(3, grid_size - 3):
        c_pos = min(grid_size - 2, max(1, fb_col))
        base_map[r, c_pos] = 0

# ==========================================================
# อัลกอริทึมสโตแคสติกเซลลูลาร์ออโตมาตา (Alexandridis et al., 2008)
# ==========================================================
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
        "เหนือ (N)",
        "ตะวันออกเฉียงเหนือ (NE)",
        "ตะวันออก (E)",
        "ตะวันออกเฉียงใต้ (SE)",
        "ใต้ (S)",
        "ตะวันตกเฉียงใต้ (SW)",
        "ตะวันตก (W)",
        "ตะวันตกเฉียงเหนือ (NW)",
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
    record_frames: bool = False,
):
    """
    แบบจำลองเซลลูลาร์ออโตมาตาเชิงฟิสิกส์ที่ปรับสเกลตามขนาดช่องจริง (cell_meters)
    และคิดปัจจัยอุณหภูมิ ความชื้นสัมพัทธ์ ฝน ความชันภูเขา และเวกเตอร์ลมจริง
    """
    f_rh = max(0.03, 2.4 * np.exp(-0.035 * humidity) - 0.08)
    f_temp = float(np.clip((temp_c - 5.0) / 25.0, 0.25, 1.6))
    f_rain = float(np.exp(-1.5 * max(0.0, rain_mm)))

    # ความแปรปรวนเชิงสโตแคสติกของลมและความแห้งแล้งในแต่ละรอบมอนติคาร์โล
    w_run = max(0.2, wind_speed * float(sim_rng.uniform(0.75, 1.35)))
    dry_run = float(sim_rng.uniform(0.82, 1.22))
    f_veg_center = float(np.clip(0.3 + 1.1 * ndvi_grid[ig_row, ig_col], 0.1, 1.3))
    ros_ref = 260.0 * f_veg_center * f_rh * dry_run * f_temp * f_rain * np.exp(0.11 * w_run)

    # ระยะเวลาการเผาไหม้ของแต่ละช่องแปรผันตามขนาดช่องจริง
    burn_life = int(np.clip(np.ceil((cell_meters / max(ros_ref, 50.0)) / dt_hours) + 1, 2, steps))

    grid = init_map.copy()
    grid[ig_row, ig_col] = 2
    life = np.zeros((grid_size, grid_size), dtype=int)
    life[ig_row, ig_col] = burn_life
    prog = np.zeros((grid_size, grid_size), dtype=float)
    prog[ig_row, ig_col] = 1.0

    # พื้นที่ไฟเริ่มต้นแบบสมจริง (จุดไฟขนาดเล็ก ~0.25 เฮกตาร์ ไม่ใช่เต็มช่องใหญ่ทันที)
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

                        # อัตราการลุกลามจริง (เมตร/ชั่วโมง)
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
            # เมื่อไฟยังไม่ข้ามขอบช่องแรก ประมาณพื้นที่วงรีจริงจาก ROS × เวลา
            eff_r = max(18.0, ros_ref * elapsed_hr * 0.55)
            eff_ha = min(cell_area_ha * 0.85, (np.pi * eff_r * (eff_r * 0.65)) / 10000.0)
        else:
            partial_cells = float(np.sum(np.clip(prog[grid == 1], 0.0, 1.0) * 0.45))
            eff_ha = (n_full + partial_cells) * cell_area_ha
        area_history.append(float(eff_ha))

    return grid, area_history, grid_history, float(area_history[-1])


@st.fragment(run_every=300 if auto_refresh_5min else None)
def render_live_dashboard():
    weather = fetch_live_weather(lat, lon)
    if weather_mode == "📡 อากาศจริงวันนี้ (Open-Meteo)":
        wind_speed = max(weather["wind_speed"], 0.2)
        wind_from_deg = weather["wind_from_deg"]
        humidity = weather["humidity"]
        temp_c = weather["temp_c"]
        rain_mm = weather["rain_mm"]
    elif weather_mode.startswith("🔥"):
        wind_speed = 8.0
        wind_from_deg = 225.0
        humidity = 22.0
        temp_c = 38.0
        rain_mm = 0.0
    else:
        wind_speed = manual_wind_speed
        wind_from_deg = manual_wind_from_deg
        humidity = manual_humidity
        temp_c = manual_temp_c
        rain_mm = manual_rain_mm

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
        danger_label = "🔴 เสี่ยงรุนแรงมาก"
    elif danger_score >= 42:
        danger_label = "🟠 เสี่ยงสูง"
    elif danger_score >= 25:
        danger_label = "🟡 เสี่ยงปานกลาง"
    else:
        danger_label = "🟢 เสี่ยงต่ำ"

    # ดึงเวลาภาพถ่ายล่าสุดของดาวเทียม Himawari-9
    hima_cfg = HIMAWARI_LAYERS[himawari_choice]
    if hima_cfg is not None:
        hima_layer_id, hima_matrix, hima_max_zoom = hima_cfg
        hima_iso_utc, hima_time_th = fetch_himawari_latest_time(hima_layer_id, hima_matrix)
    else:
        hima_layer_id, hima_matrix, hima_max_zoom = None, None, None
        hima_iso_utc, hima_time_th = None, "ไม่ได้เปิดชั้นข้อมูล Himawari-9"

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

    # เปรียบเทียบกรณีไม่มีแนวกันไฟเพื่อวัดประสิทธิภาพแนวกันไฟ
    no_fb_areas = []
    if add_firebreak:
        no_fb_map = np.ones((grid_size, grid_size), dtype=int)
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
            )
            no_fb_areas.append(nofb_ha)
        no_fb_likely = float(np.percentile(no_fb_areas, 50))
        saved_ha = max(0.0, no_fb_likely - likely_case_ha)
        saved_pct = (saved_ha / no_fb_likely * 100.0) if no_fb_likely > 0 else 0.0
    else:
        saved_ha, saved_pct, no_fb_likely = 0.0, 0.0, likely_case_ha

    # แถบสถานะเวลาถ่ายภาพดาวเทียม Himawari-9 และเวลาซิงก์
    cache_bucket = int(time.time() // 300)
    sync_time = datetime.now().strftime("%H:%M:%S")
    st.caption(
        f"📍 **พื้นที่เป้าหมาย:** `{st.session_state['target_label']}` ({lat:.4f}°N, {lon:.4f}°E) | "
        f"🛰️ **เวลาภาพดาวเทียม Himawari-9:** **{hima_time_th}** | "
        f"⏱️ **ซิงก์หน้าเว็บ:** **{sync_time} น.** (อัปเดตทุก 5 นาที: **{'เปิด' if auto_refresh_5min else 'ปิด'}**)"
    )

    # แถบตัวเลขสรุป 2 แถว แถวละ 3 การ์ดกว้างอ่านง่าย
    r1_1, r1_2, r1_3 = st.columns(3)
    r1_1.metric("🌡️ อุณหภูมิและระดับความเสี่ยง", f"{temp_c:.1f} °C", danger_label, delta_color="off")
    r1_2.metric("🌬️ ความเร็วและทิศทางลม", f"{wind_speed:.1f} ม./วิ", f"พัดไปทาง{wind_compass} ({wind_to_deg:.0f}°)", delta_color="off")
    r1_3.metric("💧 ความชื้นและฝน", f"{humidity:.0f}% RH", f"ฝน: {rain_mm:.1f} มม. • ดัชนีความแห้ง: {dryness_index}", delta_color="off")

    r2_1, r2_2, r2_3 = st.columns(3)
    r2_1.metric("🟢 กรณีต่ำสุด (เปอร์เซ็นไทล์ที่ 10)", f"{best_case_ha:.1f} เฮกตาร์", f"ประมาณ {best_case_ha * 6.25:,.0f} ไร่", delta_color="off")
    r2_2.metric("🟡 ค่าคาดการณ์ (เปอร์เซ็นไทล์ที่ 50)", f"{likely_case_ha:.1f} เฮกตาร์", f"ประมาณ {likely_case_ha * 6.25:,.0f} ไร่", delta_color="off")
    r2_3.metric("🔴 กรณีรุนแรงสุด (เปอร์เซ็นไทล์ที่ 95)", f"{worst_case_ha:.1f} เฮกตาร์", f"ประมาณ {worst_case_ha * 6.25:,.0f} ไร่", delta_color="off")

    # กล่องสรุปแนวกันไฟ และเตือนภัยฝุ่นควัน PM2.5
    b_col1, b_col2 = st.columns(2)
    with b_col1:
        if add_firebreak:
            st.success(
                f"🛡️ **ประสิทธิผลของแนวกันไฟ (SDG 15):** แนวกันไฟที่คอลัมน์ `{fb_col}` "
                f"ช่วยรักษาผืนป่าได้ **{saved_ha:.1f} เฮกตาร์** (**ลดความเสียหายลง {saved_pct:.1f}%** เทียบกับ {no_fb_likely:.1f} เฮกตาร์เมื่อไม่วางแนวกันไฟ)"
            )
        else:
            st.warning(
                "⚠️ **ยังไม่ได้วางแนวกันไฟ:** ลองติ๊กช่อง **วางแนวกันไฟสกัดกั้น (Firebreak)** ด้านซ้าย "
                "เพื่อทดสอบว่าจะช่วยปกป้องป่าได้มากแค่ไหน"
            )
    with b_col2:
        st.info(
            f"💨 **การคาดการณ์กลุ่มควัน PM2.5 (SDG 3):** ควันพิษจะลอยไปทางทิศ **{wind_compass} ({wind_to_deg:.0f}°)** "
            f"ชุมชนที่อยู่ใต้ลมจากจุด `({ig_row}, {ig_col})` ควรเตรียมป้องกันฝุ่นควัน"
        )

    # ==========================================================
    # ส่วนที่ 1: แผนที่ดาวเทียมประเทศไทยและ Himawari-9
    # ==========================================================
    st.markdown("---")
    st.subheader(f"🛰️ แผนที่ดาวเทียมประเทศไทยและ Himawari-9 (พื้นที่ศึกษา {study_km:g} × {study_km:g} กม.)")

    lat_span = study_km / 111.0
    lon_span = lat_span / max(float(np.cos(np.radians(lat))), 0.3)
    top_lat = lat + lat_span / 2
    bottom_lat = lat - lat_span / 2
    left_lon = lon - lon_span / 2
    right_lon = lon + lon_span / 2

    mc1, mc2, mc3 = st.columns([1.9, 1.0, 1.3])
    with mc1:
        map_click_mode = st.radio(
            "โหมดการคลิกบนแผนที่ (หรือกด ⬜ วาดกรอบเองมุมซ้ายบน):",
            ["📦 ย้ายกรอบพื้นที่ศึกษา", "🔥 ย้ายจุดเกิดไฟ"],
            horizontal=True,
        )
    with mc2:
        typed_km = st.number_input(
            "📏 พิมพ์ขนาดพื้นที่ศึกษา (กม.):",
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
        step_km = study_km * 0.5
        st.caption(f"เลื่อนกรอบด่วน (ครั้งละ {step_km:.1f} กม.):")
        n1, n2, n3, n4 = st.columns(4)
        nudge_lat = lat_span * 0.5
        nudge_lon = lon_span * 0.5
        if n1.button("⬅️ ตต.", use_container_width=True):
            st.session_state["pending_target"] = (lat, lon - nudge_lon, f"พิกัดเลือกเอง ({lat:.4f}°, {lon - nudge_lon:.4f}°)", None)
            st.rerun(scope="app")
        if n2.button("⬆️ น.", use_container_width=True):
            st.session_state["pending_target"] = (lat + nudge_lat, lon, f"พิกัดเลือกเอง ({lat + nudge_lat:.4f}°, {lon:.4f}°)", None)
            st.rerun(scope="app")
        if n3.button("⬇️ ต.", use_container_width=True):
            st.session_state["pending_target"] = (lat - nudge_lat, lon, f"พิกัดเลือกเอง ({lat - nudge_lat:.4f}°, {lon:.4f}°)", None)
            st.rerun(scope="app")
        if n4.button("➡️ ตอ.", use_container_width=True):
            st.session_state["pending_target"] = (lat, lon + nudge_lon, f"พิกัดเลือกเอง ({lat:.4f}°, {lon + nudge_lon:.4f}°)", None)
            st.rerun(scope="app")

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
            attr=f"JMA Himawari-9 AHI ({hima_time_th})",
            name=himawari_choice,
            overlay=True,
            control=True,
            opacity=0.55 if not regional_view else 0.72,
            max_native_zoom=hima_max_zoom,
            max_zoom=18,
        ).add_to(m)

        # ป้ายแสดงวัน-เวลาจริงของภาพถ่ายดาวเทียม Himawari-9 มุมซ้ายล่างของแผนที่
        badge_html = (
            f'<div style="position:fixed; bottom:14px; left:14px; z-index:9999; '
            f'background:rgba(15,23,42,0.88); color:#f8fafc; border:1px solid rgba(251,146,60,0.6); '
            f'border-radius:8px; padding:6px 11px; font-family:Tahoma,sans-serif; font-size:12px; '
            f'box-shadow:0 4px 12px rgba(0,0,0,0.45);">'
            f'🛰️ <b>Himawari-9</b> | ภาพถ่ายเมื่อ: <span style="color:#fdba74;"><b>{hima_time_th}</b></span>'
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
        name="ขอบเขตพื้นที่ศึกษา",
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
        tooltip=f"ทิศทางกลุ่มควันพิษ PM2.5 ({wind_compass})",
        name="แนวกลุ่มควัน PM2.5",
    ).add_to(m)

    folium.LayerControl().add_to(m)
    folium.Marker(
        [ig_lat, ig_lon],
        popup=f"จุดเริ่มต้นไฟป่า ช่อง ({ig_row}, {ig_col})",
        icon=folium.Icon(color="red", icon="fire", prefix="fa"),
    ).add_to(m)

    map_out = st_folium(
        m,
        height=470,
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
                f"พื้นที่วาดเองในไทย ({new_lat:.4f}°, {new_lon:.4f}°)",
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
                f"พื้นที่เลือกในไทย ({clamped_lat:.4f}°, {clamped_lon:.4f}°)",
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
        f"📡 **ขนาดพื้นที่ศึกษา: {study_km:g} × {study_km:g} กม.** (1 ช่อง = {cell_meters:.0f} × {cell_meters:.0f} ม. = {cell_area_ha:.2f} เฮกตาร์) "
        "— พิมพ์ขนาดที่ต้องการในช่อง **📏 พิมพ์ขนาดพื้นที่ศึกษา**, กดปุ่ม **⬜ วาดกรอบเอง**, หรือคลิกตรงไหนก็ได้บนแผนที่เพื่อย้ายกรอบ!"
    )

    # ==========================================================
    # ส่วนที่ 2: ตารางจำลองไฟป่า 25×25 แยกด้านล่างแผนที่
    # ==========================================================
    st.markdown("---")
    st.subheader("🟩 ตารางจำลองการลุกลามของไฟป่าเซลลูลาร์ออโตมาตาขนาด 25×25")

    ctrl1, ctrl2 = st.columns([3.0, 1.0])
    with ctrl1:
        inspect_step = st.slider(
            "⏱️ ดูการลุกลามของไฟป่า ณ ขั้นเวลาที่ (ขั้นละ 30 นาที):",
            min_value=0,
            max_value=sim_steps,
            value=sim_steps,
        )
    with ctrl2:
        st.write("")
        st.write("")
        play_spread = st.button("▶️ เล่นแอนิเมชันการลุกลาม", type="primary", use_container_width=True)

    st.markdown(
        """
        <div class="legend-bar">
            <span><span class="legend-dot" style="background:#1e90ff;"></span><b>แนวกันไฟ / ไม่ติดไฟ</b></span>
            <span><span class="legend-dot" style="background:#2e8b57;"></span><b>ป่าไม้ปลอดภัย</b></span>
            <span><span class="legend-dot" style="background:#ff4500;"></span><b>กำลังเกิดไฟไหม้</b></span>
            <span><span class="legend-dot" style="background:#334155;border:1px solid #64748b;"></span><b>มอดดับแล้ว</b></span>
            <span><span class="legend-dot" style="background:#facc15;"></span><b>เสี่ยงต่ำ</b></span>
            <span><span class="legend-dot" style="background:#dc2626;"></span><b>เสี่ยงสูง (70%+)</b></span>
            <span>⭐ <b>ดาว:</b> จุดเริ่มต้นไฟป่า</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cell_counts_placeholder = st.empty()

    def format_25x25_axes(ax):
        ax.set_xticks(np.arange(0, grid_size, 2))
        ax.set_yticks(np.arange(0, grid_size, 2))
        ax.set_xticks(np.arange(-0.5, grid_size, 1), minor=True)
        ax.set_yticks(np.arange(-0.5, grid_size, 1), minor=True)
        ax.grid(which="minor", color="#ffffff", linestyle="-", linewidth=0.55, alpha=0.65)
        ax.tick_params(which="minor", bottom=False, left=False)
        ax.set_xlabel("คอลัมน์ (0–24, ตะวันตก → ตะวันออก)")
        ax.set_ylabel("แถว (0–24, เหนือ → ใต้)")

    g_left, g_right = st.columns(2)

    with g_left:
        st.markdown("#### 🔥 ตารางการลุกลามของไฟป่าทีละขั้น (25×25 ช่อง)")
        cell_grid_placeholder = st.empty()

    with g_right:
        st.markdown("#### 🎲 แผนที่ความเสี่ยงมอนติคาร์โลและระดับความสูง (25×25 ช่อง)")
        tab_risk, tab_elev = st.tabs(["🎲 แผนที่โอกาสไฟไหม้ (%)", "⛰️ ระดับความสูงภูมิประเทศ 3 มิติ (เมตร)"])

        with tab_risk:
            fig_r, ax_r = plt.subplots(figsize=(6.2, 5.2))
            im_r = ax_r.imshow(prob_heatmap, cmap="hot_r", vmin=0, vmax=100)
            ax_r.plot(ig_col, ig_row, "c*", markersize=13, label="จุดเริ่มไฟ")
            ax_r.set_title(f"ความน่าจะเป็นการลุกลามมอนติคาร์โล ({n_runs} รอบ)")
            format_25x25_axes(ax_r)
            cb_r = plt.colorbar(im_r, ax=ax_r, fraction=0.046, label="โอกาสเกิดไฟไหม้ (%)")
            cb_r.ax.yaxis.label.set_color("#e2e8f0")
            cb_r.ax.tick_params(colors="#cbd5e1")
            plt.tight_layout()
            st.pyplot(fig_r)
            plt.close(fig_r)

        with tab_elev:
            fig_e, ax_e = plt.subplots(figsize=(6.2, 5.2))
            im_e = ax_e.imshow(elevation, cmap="terrain")
            ax_e.plot(ig_col, ig_row, "r*", markersize=13, label="จุดเริ่มไฟ")
            ax_e.set_title("ความสูงภูมิประเทศ 3 มิติจากดาวเทียม (เมตร)")
            format_25x25_axes(ax_e)
            cb_e = plt.colorbar(im_e, ax=ax_e, fraction=0.046, label="ความสูง (เมตร)")
            cb_e.ax.yaxis.label.set_color("#e2e8f0")
            cb_e.ax.tick_params(colors="#cbd5e1")
            plt.tight_layout()
            st.pyplot(fig_e)
            plt.close(fig_e)

    def draw_spread_grid(step_idx: int):
        frame_grid = sample_history[step_idx]
        n_fb = int(np.sum(frame_grid == 0))
        n_forest = int(np.sum(frame_grid == 1))
        n_burning = int(np.sum(frame_grid == 2))
        n_burned = int(np.sum(frame_grid == 3))

        with cell_counts_placeholder.container():
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("🔥 กำลังไหม้", f"{n_burning} ช่อง")
            c2.metric("⬛ ไหม้แล้ว", f"{n_burned} ช่อง")
            c3.metric("🟩 ป่าปลอดภัย", f"{n_forest} ช่อง")
            c4.metric("🟦 แนวกันไฟ", f"{n_fb} ช่อง")

        fig_c, ax_c = plt.subplots(figsize=(6.2, 5.2))
        cmap_ca = ListedColormap(["#1e90ff", "#2e8b57", "#ff4500", "#1e293b"])
        ax_c.imshow(frame_grid, cmap=cmap_ca, vmin=0, vmax=3)
        ax_c.plot(ig_col, ig_row, "y*", markersize=13, markeredgecolor="black", label="จุดเริ่มไฟ")
        ax_c.set_title(
            f"การลุกลาม 25×25 — เวลา {step_idx * dt_hours:.1f}/{forecast_hours} ชม. (ลมไปทาง{wind_compass})"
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

    # ส่วนที่ 3: กราฟแนวโน้มพื้นที่เสียหายตามเวลา และตารางจุดเสี่ยงสูงสุด + ดาวน์โหลด CSV
    st.markdown("---")
    c_chart, c_table = st.columns([1.35, 1.0])

    with c_chart:
        st.subheader("📈 กราฟการขยายตัวของพื้นที่ไฟไหม้ตามเวลาจริง (มอนติคาร์โล)")
        fig2, ax2 = plt.subplots(figsize=(8, 3.4))
        t_hours = np.arange(0, sim_steps + 1) * dt_hours
        ax2.fill_between(t_hours, hist_p10, hist_p95, color="#fb923c", alpha=0.25, label="ช่วงความน่าจะเป็น 10%–95%")
        ax2.plot(t_hours, hist_p95, "--", color="#dc2626", linewidth=1.6, label="กรณีรุนแรงสุด (95%)")
        ax2.plot(t_hours, hist_p50, "-", color="#ea580c", linewidth=2.4, label="ค่าคาดการณ์ปานกลาง (50%)")
        ax2.plot(t_hours, hist_p10, ":", color="#16a34a", linewidth=1.6, label="กรณีความเสียหายต่ำสุด (10%)")
        ax2.set_xlabel("เวลาหลังเกิดไฟป่า (ชั่วโมง)")
        ax2.set_ylabel("พื้นที่ไฟไหม้สะสม (เฮกตาร์)")
        ax2.grid(True, linestyle="--", color="#334155", alpha=0.6)
        ax2.legend(loc="upper left", fontsize=8.5, facecolor="#0f172a", edgecolor="#334155")
        plt.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

    with c_table:
        st.subheader("🚨 ช่องกริดที่มีความเสี่ยงสูงสุดและส่งออกข้อมูล")
        cell_records = []
        for r in range(grid_size):
            for c in range(grid_size):
                cell_records.append(
                    {
                        "แถว": r,
                        "คอลัมน์": c,
                        "ความสูง (ม.)": round(float(elevation[r, c]), 1),
                        "NDVI": round(float(ndvi_grid[r, c]), 2),
                        "โอกาสไฟไหม้ (%)": round(float(prob_heatmap[r, c]), 1),
                    }
                )
        top_cells = sorted(cell_records, key=lambda x: x["โอกาสไฟไหม้ (%)"], reverse=True)[:8]
        st.dataframe(top_cells, use_container_width=True, hide_index=True, height=230)

        csv_buf = io.StringIO()
        writer = csv.DictWriter(
            csv_buf, fieldnames=["แถว", "คอลัมน์", "ความสูง (ม.)", "NDVI", "โอกาสไฟไหม้ (%)"]
        )
        writer.writeheader()
        writer.writerows(cell_records)
        st.download_button(
            "📥 ดาวน์โหลดข้อมูลความเสี่ยงทั้ง 25×25 ช่อง (CSV)",
            data=csv_buf.getvalue().encode("utf-8-sig"),
            file_name=f"wildfire_25x25_{lat:.3f}_{lon:.3f}.csv",
            mime="text/csv",
            use_container_width=True,
        )


render_live_dashboard()

# ==========================================================
# แผงสมการคณิตศาสตร์และ SDGs (สำหรับกรรมการประกวด)
# ==========================================================
with st.expander("📐 ดูสมการคณิตศาสตร์และความสอดคล้องกับ UN SDGs (สำหรับคณะกรรมการ)", expanded=False):
    st.markdown(
        r"""
        ### 1. สมการอัตราการลุกลามเชิงฟิสิกส์และเซลลูลาร์ออโตมาตาเชิงความน่าจะเป็น
        พัฒนาต่อยอดจาก **Alexandridis et al. (2008)** และ **Rothermel (1972)** โดยคำนวณอัตราการลุกลามจริง $ROS$ (เมตร/ชั่วโมง) จากอุณหภูมิ ($T$), ความชื้นสัมพัทธ์ ($RH$), ปริมาณฝน, ดัชนีพืชพรรณ ($NDVI$), ความชันภูเขา ($\theta_s$), และเวกเตอร์ลม ($\vec{V}$):
        $$ROS = R_0 \cdot f_{\text{veg}}(NDVI) \cdot f_{\text{RH}}(RH) \cdot f_T(T) \cdot f_{\text{rain}} \cdot \exp(a \cdot \theta_s) \cdot \exp\Big(c_1 V + c_2 V (\cos\phi - 1)\Big)$$
        และคำนวณสัดส่วนการข้ามช่องกริดขนาดจริง $d$ เมตร ในขั้นเวลา $\Delta t = 0.5\text{ ชม.}$ ทำให้ผลลัพธ์พื้นที่เสียหาย **สมจริงและไม่เพี้ยนเมื่อขยายขนาดพื้นที่ศึกษา ($1\text{–}100\text{ กม.}$)**
        * **มุมความลาดชันของภูเขา ($\theta_s$):** คำนวณจากตรีโกณมิติ $\theta_s = \arctan\left(\frac{z(i',j') - z(i,j)}{d}\right)$ โดยใช้ข้อมูลความสูง 3 มิติ (SRTM DEM)
        * **มุมความสอดคล้องของเวกเตอร์ลม ($\phi$):** มุมระหว่างทิศทางที่ลมพัดจริง $\vec{V}$ กับทิศทางที่ไฟลุกลามไปยังช่องข้างเคียง $\vec{d}$
        * **ความสอดคล้องกับเป้าหมาย UN SDGs:** **SDG 13** (รับมือการเปลี่ยนแปลงสภาพภูมิอากาศ), **SDG 15** (อนุรักษ์ป่าไม้และระบบนิเวศบนบก), **SDG 11** (เมืองและชุมชนที่ปลอดภัยจากภัยพิบัติ), และ **SDG 3** (ลดผลกระทบทางสุขภาพจากฝุ่นควันพิษ PM2.5)
        """
    )
