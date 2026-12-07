import pandas as pd
import streamlit as st

st.set_page_config(page_title="Dashboard Penjualan", layout="wide")
st.title("📊 Dashboard Penjualan")

uploaded_file = st.sidebar.file_uploader("Upload CSV", type=["csv"])
if not uploaded_file:
    st.info("Unggah file CSV melalui sidebar terlebih dahulu.")
    st.stop()

df = pd.read_csv(uploaded_file)

# Filter selectbox di sidebar
kat = st.sidebar.selectbox("Kategori", ["Semua"] + sorted(df["Kategori"].dropna().unique().tolist()))
metode = st.sidebar.selectbox("Metode Pembayaran", ["Semua"] + sorted(df["Metode_Pembayaran"].dropna().unique().tolist()))

if kat != "Semua":
    df = df[df["Kategori"] == kat]
if metode != "Semua":
    df = df[df["Metode_Pembayaran"] == metode]

if df.empty:
    st.warning("Data kosong untuk filter yang dipilih.")
    st.stop()

# Metric
c1, c2 = st.columns(2)
c1.metric("Total Pendapatan", f"Rp {df['Total_Pendapatan'].sum():,.0f}".replace(",", "."))
c2.metric("Total Item Terjual", f"{df['Jumlah_Terjual'].sum():,}".replace(",", "."))

# Grafik
st.subheader("Tren Pendapatan Harian")
st.line_chart(df.groupby("Tanggal")["Total_Pendapatan"].sum().sort_index()) 
