import streamlit as st
import pandas as pd
import os
import io
from datetime import date

# Nama file penyimpan data tagihan
DATA_FILE = "data_tagihan_excel.csv"

def load_data():
    if os.path.exists(DATA_FILE):
        df_loaded = pd.read_csv(DATA_FILE)
        
        # 1. Pastikan kolom Teks/String terkonversi dengan benar
        for col_text in ["Tanggal", "Nama Pelanggan", "Alamat", "Nomor HP", "Status"]:
            if col_text in df_loaded.columns:
                df_loaded[col_text] = df_loaded[col_text].fillna("").astype(str)
                
        # 2. Pastikan kolom Angka terkonversi dengan benar
        for col_num in ["Jumlah Tagihan", "Jumlah Dibayar", "Sisa Tagihan"]:
            if col_num in df_loaded.columns:
                df_loaded[col_num] = pd.to_numeric(df_loaded[col_num], errors='coerce').fillna(0.0)
                
        return df_loaded
    else:
        # Template awal data tagihan jika belum ada data
        return pd.DataFrame({
            "ID": [1, 2],
            "Tanggal": [str(date.today()), str(date.today())],
            "Nama Pelanggan": ["Budi Santoso", "Siti Aminah"],
            "Alamat": ["Jl. Mawar No. 12", "Jl. Anggrek No. 45"],
            "Nomor HP": ["081234567890", "085678901234"],
            "Jumlah Tagihan": [500000.0, 750000.0],
            "Jumlah Dibayar": [500000.0, 750000.0],
            "Sisa Tagihan": [0.0, 0.0],
            "Status": ["Lunas", "Lunas"]
        })

def save_data(df):
    df.to_csv(DATA_FILE, index=False)

st.set_page_config(
    page_title="Data Tagihan - Mode Excel", 
    page_icon="📊", 
    layout="wide"
)

# -------------------------------------------------------------
# STYLING TAMPILAN ALA MICROSOFT EXCEL
# -------------------------------------------------------------
st.markdown("""
    <style>
    .stApp {
        background-color: #F3F3F3;
        color: #000000;
    }
    .excel-header {
        background-color: #107C41;
        color: white;
        padding: 12px 20px;
        border-radius: 6px;
        font-weight: bold;
        font-size: 20px;
        margin-bottom: 15px;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #D1D1D1;
        border-radius: 4px;
        padding: 10px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }
    div[data-testid="stMetricValue"] {
        color: #107C41 !important;
        font-weight: bold !important;
    }
    .stButton>button {
        background-color: #107C41;
        color: white !important;
        font-weight: 600;
        border: 1px solid #0B5A2F;
        border-radius: 4px;
    }
    .stButton>button:hover {
        background-color: #0B5A2F;
    }
    </style>
""", unsafe_allow_html=True)

# Header Utama
st.markdown('<div class="excel-header">📊 Microsoft Excel - Workbook Data Tagihan</div>', unsafe_allow_html=True)

# Load data ke session state
if 'df_tagihan' not in st.session_state:
    st.session_state.df_tagihan = load_data()

df = st.session_state.df_tagihan

# -------------------------------------------------------------
# FITUR UPLOAD FILE EXCEL / CSV
# -------------------------------------------------------------
with st.expander("📤 **Import / Masukkan Data dari File Excel (.xlsx / .csv)**", expanded=False):
    uploaded_file = st.file_uploader("Pilih file Excel dari laptop/HP Anda:", type=["xlsx", "xls", "csv"])
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'):
                df_imported = pd.read_csv(uploaded_file)
            else:
                df_imported = pd.read_excel(uploaded_file)
            
            required_cols = ["ID", "Tanggal", "Nama Pelanggan", "Alamat", "Nomor HP", "Jumlah Tagihan", "Jumlah Dibayar"]
            
            if all(col in df_imported.columns for col in required_cols):
                for col_text in ["Tanggal", "Nama Pelanggan", "Alamat", "Nomor HP"]:
                    df_imported[col_text] = df_imported[col_text].fillna("").astype(str)
                for col_num in ["Jumlah Tagihan", "Jumlah Dibayar"]:
                    df_imported[col_num] = pd.to_numeric(df_imported[col_num], errors='coerce').fillna(0.0)
                
                df_imported["Sisa Tagihan"] = (df_imported["Jumlah Tagihan"] - df_imported["Jumlah Dibayar"]).apply(lambda x: max(0.0, x))
                df_imported["Status"] = df_imported.apply(lambda r: "Lunas" if r["Sisa Tagihan"] == 0 and r["Jumlah Tagihan"] > 0 else "Belum Lunas", axis=1)

                if st.button("✅ Impor & Gantikan Data Sekarang"):
                    st.session_state.df_tagihan = df_imported
                    save_data(df_imported)
                    st.success("File Excel berhasil diimpor sepenuhnya!")
                    st.rerun()
            else:
                st.error(f"Format kolom Excel tidak sesuai! Pastikan file Excel Anda memiliki kolom: {', '.join(required_cols)}")
        except Exception as e:
            st.error(f"Gagal membaca file: {e}")

# -------------------------------------------------------------
# PERHITUNGAN KARTU RINGKASAN ATAS (AKURAT & SERAGAM)
# -------------------------------------------------------------
# Mengubah string/null menjadi angka murni agar total di atas akurat
total_semua = float(pd.to_numeric(df["Jumlah Tagihan"], errors='coerce').fillna(0).sum())
total_masuk = float(pd.to_numeric(df["Jumlah Dibayar"], errors='coerce').fillna(0).sum())

# Kalkulasi Ulang Sisa Tagihan agar benar-benar 0 jika bayar == tagihan
df["Sisa Tagihan"] = (pd.to_numeric(df["Jumlah Tagihan"], errors='coerce').fillna(0) - pd.to_numeric(df["Jumlah Dibayar"], errors='coerce').fillna(0)).apply(lambda x: max(0.0, float(x)))
total_piutang = float(df["Sisa Tagihan"].sum())

# TAMPILKAN METRICS CARDS
col_m1, col_m2, col_m3 = st.columns(3)
col_m1.metric("🔴 Total Sisa Tagihan (Piutang)", f"Rp {total_piutang:,.0f}")
col_m2.metric("🟢 Total Uang Masuk", f"Rp {total_masuk:,.0f}")
col_m3.metric("🔵 Total Keseluruhan Tagihan", f"Rp {total_semua:,.0f}")

st.divider()

# -------------------------------------------------------------
# FITUR PENCARIAN CEPAT
# -------------------------------------------------------------
col_search1, col_search2 = st.columns([2, 1])

with col_search1:
    search_keyword = st.text_input(
        "🔎 **Pencarian Cepat Data Excel:**", 
        placeholder="Ketik Nama, No HP, atau Alamat...",
    )

with col_search2:
    filter_status = st.selectbox("Filter Status:", ["Semua Status", "Belum Lunas", "Lunas"])

# Filter Data untuk Tampilan Tabel
df_display = df.copy()

if search_keyword.strip():
    df_display = df_display[
        df_display["Nama Pelanggan"].astype(str).str.contains(search_keyword, case=False, na=False) |
        df_display["Nomor HP"].astype(str).str.contains(search_keyword, case=False, na=False) |
        df_display["Alamat"].astype(str).str.contains(search_keyword, case=False, na=False)
    ]

if filter_status != "Semua Status":
    df_display = df_display[df_display["Status"] == filter_status]

st.caption("💡 *Ubah angka di tabel, lalu klik tombol **'💾 Simpan Perubahan'** di bawah agar Total di Atas Otomatis Berubah!*")

# -------------------------------------------------------------
# TABEL INTERAKTIF BISA DI-EDIT
# -------------------------------------------------------------
edited_df = st.data_editor(
    df_display,
    num_rows="dynamic",
    use_container_width=True,
    height=400,
    key="editor_tagihan",
    column_config={
        "ID": st.column_config.NumberColumn("ID", width=60),
        "Tanggal": st.column_config.TextColumn("Tanggal", width=110),
        "Nama Pelanggan": st.column_config.TextColumn("Nama Pelanggan", width=180),
        "Alamat": st.column_config.TextColumn("Alamat", width=220),
        "Nomor HP": st.column_config.TextColumn("Nomor HP", width=130),
        "Jumlah Tagihan": st.column_config.NumberColumn("Jumlah Tagihan", format="Rp %d", width=140),
        "Jumlah Dibayar": st.column_config.NumberColumn("Jumlah Dibayar", format="Rp %d", width=140),
        "Sisa Tagihan": st.column_config.NumberColumn("Sisa Tagihan", format="Rp %d", width=140),
        "Status": st.column_config.SelectboxColumn("Status", options=["Belum Lunas", "Lunas"], width=110),
    }
)

st.divider()

# -------------------------------------------------------------
# TOMBOL SIMPAN (PROSES OTOMATIS JADI NOL)
# -------------------------------------------------------------
col_btn1, col_btn2 = st.columns([1, 4])

with col_btn1:
    if st.button("💾 Simpan Perubahan", use_container_width=True):
        # Update perubahan dari tabel ke dataframe utama
        for idx in edited_df.index:
            if idx in df.index:
                df.loc[idx] = edited_df.loc[idx]
            else:
                df = pd.concat([df, pd.DataFrame([edited_df.loc[idx]])], ignore_index=True)
        
        # Hitung Ulang Sisa Tagihan & Status untuk setiap baris
        for i in df.index:
            try:
                tagihan = float(df.loc[i, "Jumlah Tagihan"]) if pd.notnull(df.loc[i, "Jumlah Tagihan"]) else 0.0
                dibayar = float(df.loc[i, "Jumlah Dibayar"]) if pd.notnull(df.loc[i, "Jumlah Dibayar"]) else 0.0
            except:
                tagihan, dibayar = 0.0, 0.0
            
            sisa = max(0.0, tagihan - dibayar)
            df.loc[i, "Jumlah Tagihan"] = tagihan
            df.loc[i, "Jumlah Dibayar"] = dibayar
            df.loc[i, "Sisa Tagihan"] = sisa
            df.loc[i, "Status"] = "Lunas" if sisa == 0 else "Belum Lunas"
            
        # Simpan ke session state dan CSV
        st.session_state.df_tagihan = df
        save_data(df)
        
        st.success("Data Berhasil Disimpan!")
        st.rerun()  # Refresh halaman agar ringkasan kartu di atas langsung update ke 0

# Export Excel (.xlsx)
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
    df.to_excel(writer, index=False, sheet_name='Data_Tagihan')
buffer.seek(0)

with col_btn2:
    st.download_button(
        label="📥 Download Semua Data Tagihan (.xlsx Excel)",
        data=buffer,
        file_name="Data_Tagihan_Excel.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )