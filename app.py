import streamlit as st
import requests
import pandas as pd
import json
import time

# ==========================================
# ⚙️ KONFIGURATION
# ==========================================
# I en riktig app lägger du denna i "Secrets" på servern, inte direkt i koden
SERPER_API_KEY = "9ee2ebc606cd12275cdd65f52ff616aa1bbf97c3" 

# ==========================================
# 🛠 FUNKTIONER (Anpassade för webb)
# ==========================================
def get_towns(city):
    """Hämtar grannkommuner för kartläggning."""
    try:
        headers = {'User-Agent': 'VexeroWebTool'}
        geo = requests.get(f"https://nominatim.openstreetmap.org/search?q={city},Sweden&format=json&limit=1", headers=headers, timeout=5).json()
        if not geo: return None, []
        
        lat, lon = geo[0]['lat'], geo[0]['lon']
        query = f'[out:json][timeout:25];(node["place"~"city|town"](around:50000,{lat},{lon}););out tags;'
        r = requests.post("https://overpass-api.de/api/interpreter", data={'data': query}, timeout=20)
        
        towns = []
        if r.status_code == 200:
            for el in r.json().get('elements', []):
                name = el.get('tags', {}).get('name')
                if name and name.lower() != city.lower():
                    towns.append(name)
        return lat, sorted(list(set(towns)))[:8] # Top 8 för snabbhet
    except: return None, []

def check_rank(kw, loc, domain, api_key):
    """Kollar ranking 1-100 (Sida 1-10)."""
    headers = {'X-API-KEY': api_key, 'Content-Type': 'application/json'}
    # Vi kollar topp 100 direkt för snabbhet i webb-appen
    payload = json.dumps({"q": kw, "gl": "se", "hl": "sv", "location": f"{loc}, Sweden", "num": 100})
    
    try:
        r = requests.post("https://google.serper.dev/search", headers=headers, data=payload)
        data = r.json()
        organic = data.get("organic", [])
        
        if not organic: return 0, "Ingen data"
        
        leader = organic[0].get("title", "Okänd")
        
        for item in organic:
            if domain in item.get("link", "").lower():
                return item.get("position"), leader
        
        return 0, leader
    except: return 0, "Fel"

# ==========================================
# 🎨 WEBB-GRÄNSSNITTET (Streamlit)
# ==========================================
st.set_page_config(page_title="Vexero Synlighets-Koll", page_icon="🚀")

# Header / Branding
st.title("🚀 Vexero Growth Suite")
st.subheader("Syns du där dina kunder finns?")
st.write("Gör en gratis analys av din lokala dominans. Vi skannar din stad + 60 min omnejd.")

# Input-formulär
with st.form("scanner_form"):
    col1, col2 = st.columns(2)
    with col1:
        website = st.text_input("Din hemsida (t.ex. elcab.se)", placeholder="elcab.se")
        city = st.text_input("Din stad (t.ex. Göteborg)", placeholder="Göteborg")
    with col2:
        keyword = st.text_input("Sökord (t.ex. elektriker)", placeholder="elektriker")
        email = st.text_input("Din e-post (för rapporten)", placeholder="namn@foretag.se")
    
    submit_btn = st.form_submit_button("🔍 Starta Analys")

# Logik när knappen trycks
if submit_btn:
    if not website or not city or not keyword:
        st.error("Vänligen fyll i alla fält!")
    else:
        # Rensa URL
        clean_site = website.replace("https://","").replace("http://","").split("/")[0].lower()
        
        with st.status("📡 Lokaliserar marknaden...", expanded=True) as status:
            lat, towns = get_towns(city)
            
            if not lat:
                status.update(label="Kunde inte hitta staden!", state="error")
                st.stop()
            
            target_locations = [city.title()] + towns
            st.write(f"✅ Hittade {len(towns)} viktiga orter runt {city.title()}.")
            
            # Skapa progress bar
            progress_bar = st.progress(0)
            results = []
            
            status.update(label="🔎 Skannar Google i realtid...", state="running")
            
            for i, loc in enumerate(target_locations):
                # Uppdatera progress
                progress_bar.progress((i + 1) / len(target_locations))
                
                # Kör sökning
                pos, leader = check_rank(keyword, loc, clean_site, SERPER_API_KEY)
                
                # Snygga till resultatet
                rank_text = f"#{pos}" if pos > 0 else "Ej i Topp 100 ❌"
                status_icon = "✅" if pos > 0 and pos <= 10 else "⚠️" if pos > 0 else "🔴"
                
                results.append({
                    "Ort": loc,
                    "Din Placering": rank_text,
                    "Marknadsledare": leader,
                    "Status": status_icon
                })
                time.sleep(0.1) # Snäll mot API:et

            status.update(label="✅ Analys klar!", state="complete")

        # Visa Resultat
        st.divider()
        st.subheader(f"Resultat för {clean_site}")
        
        df = pd.DataFrame(results)
        
        # Visa data som en snygg tabell
        st.dataframe(
            df[["Status", "Ort", "Din Placering", "Marknadsledare"]],
            hide_index=True,
            use_container_width=True
        )

        # Analys-text (Hormozi style)
        missed_opportunities = len([r for r in results if "❌" in r["Din Placering"]])
        
        st.warning(f"""
        **Analys:** Ni missar potentiella kunder i **{missed_opportunities} av {len(results)}** orter i ert närområde.
        Samtidigt ser vi att konkurrenter dominerar sökresultaten där ni borde synas.
        """)
        
        st.info("💡 Vi har ett system (Vexero Growth Suite) som fixar detta på 90 dagar. Vill du veta hur?")
        
        if st.button("👉 Boka en gratis strategi-genomgång"):
            st.markdown("[Klicka här för att boka tid](https://din-bokningslank.se)")