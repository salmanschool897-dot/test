import streamlit as st

st.set_page_config(page_title="Smart Laundry Sederhana", layout="centered")

# Inisialisasi Data Sementara (Session State)
if 'orders' not in st.session_state:
    st.session_state.orders = [
        {"id": "INV-01", "nama": "Andi", "berat": 3, "total": 18000, "status": "Dicuci", "bayar": "Lunas"},
        {"id": "INV-02", "nama": "Siti", "berat": 5, "total": 20000, "status": "Siap Ambil", "bayar": "Belum Bayar"}
    ]

if 'mesin' not in st.session_state:
    st.session_state.mesin = [
        {"nama": "Mesin 01", "aktif": True, "sisaMenit": 25, "suhu": "32°C"},
        {"nama": "Mesin 02", "aktif": False, "sisaMenit": 0, "suhu": "28°C"},
        {"nama": "Mesin 03", "aktif": True, "sisaMenit": 12, "suhu": "35°C"},
        {"nama": "Mesin 04", "aktif": False, "sisaMenit": 0, "suhu": "27°C"}
    ]

st.title("🧺 Smart Laundry Sederhana")

# 4 Tab Navigasi Utama
tab1, tab2, tab3, tab4 = st.tabs(["1. Kasir", "2. Tracking", "3. Mesin IoT", "4. Laporan"])

urutan_status = ['Antrian', 'Dicuci', 'Siap Ambil', 'Selesai']

# --- TAB 1: KASIR & ORDER ---
with tab1:
    st.subheader("Input Order Baru")
    nama = st.text_input("Nama Pelanggan")
    
    layanan_dict = {
        "Cuci Komplit (Rp 6.000/kg)": 6000,
        "Cuci Kering (Rp 4.000/kg)": 4000,
        "Kilat 3 Jam (Rp 10.000/kg)": 10000
    }
    pilihan_layanan = st.selectbox("Pilih Layanan", list(layanan_dict.keys()))
    harga_per_kg = layanan_dict[pilihan_layanan]
    
    berat = st.number_input("Berat (Kg)", min_value=1, value=1)
    bayar = st.selectbox("Status Pembayaran", ["Lunas", "Belum Bayar"])
    
    total_harga = harga_per_kg * berat
    st.info(f"Total Harga: **Rp {total_harga:,}".replace(',', '.') + "**")
    
    if st.button("Simpan Order"):
        if not nama.strip():
            st.warning("Nama pelanggan harus diisi!")
        else:
            inv_id = f"INV-0{len(st.session_state.orders) + 1}"
            st.session_state.orders.append({
                "id": inv_id,
                "nama": nama,
                "berat": berat,
                "total": total_harga,
                "status": "Antrian",
                "bayar": bayar
            })
            st.success(f"Order {inv_id} berhasil disimpan!")

# --- TAB 2: TRACKING CUCIAN ---
with tab2:
    st.subheader("Status & Tracking Cucian")
    if not st.session_state.orders:
        st.info("Belum ada order.")
    else:
        for i, o in enumerate(st.session_state.orders):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{o['id']} - {o['nama']}** ({o['berat']} kg)")
                st.write(f"Status: **{o['status']}** | Bayar: {o['bayar']}")
            with col2:
                idx_sekarang = urutan_status.index(o['status'])
                if idx_sekarang < len(urutan_status) - 1:
                    if st.button("Proses Lanjut", key=f"track_{i}"):
                        st.session_state.orders[i]['status'] = urutan_status[idx_sekarang + 1]
                        st.rerun()
                else:
                    st.write("Selesai ✅")
            st.divider()

# --- TAB 3: MESIN IoT ---
with tab3:
    st.subheader("Monitoring Mesin Cuci (IoT)")
    cols = st.columns(2)
    for i, m in enumerate(st.session_state.mesin):
        with cols[i % 2]:
            st.markdown(f"### {m['nama']}")
            status_teks = "🟢 BERJALAN" if m['aktif'] else "⚪ STANDBY"
            st.write(f"Status: {status_teks}")
            st.write(f"Sisa Waktu: {m['sisaMenit']} min | Suhu: {m['suhu']}")
            
            label_btn = "Matikan" if m['aktif'] else "Mulai Cuci"
            if st.button(label_btn, key=f"mesin_{i}"):
                st.session_state.mesin[i]['aktif'] = not m['aktif']
                st.session_state.mesin[i]['sisaMenit'] = 45 if not m['aktif'] else 0
                st.session_state.mesin[i]['suhu'] = "34°C" if not m['aktif'] else "28°C"
                st.rerun()
            st.divider()

# --- TAB 4: LAPORAN KEUANGAN ---
with tab4:
    st.subheader("Laporan Pemasukan")
    total_lunas = sum(o['total'] for o in st.session_state.orders if o['bayar'] == 'Lunas')
    total_piutang = sum(o['total'] for o in st.session_state.orders if o['bayar'] == 'Belum Bayar')
    
    c1, c2 = st.columns(2)
    c1.metric("Total Lunas", f"Rp {total_lunas:,}".replace(',', '.'))
    c2.metric("Belum Bayar", f"Rp {total_piutang:,}".replace(',', '.'))
    
    st.divider()
    st.write("### Daftar Transaksi")
    for i, o in enumerate(st.session_state.orders):
        col1, col2 = st.columns([3, 1])
        with col1:
            st.text(f"{o['id']} | {o['nama']} | Rp {o['total']:,} | {o['bayar']}")
        with col2:
            if o['bayar'] == 'Belum Bayar':
                if st.button("Lunasi", key=f"lunas_{i}"):
                    st.session_state.orders[i]['bayar'] = 'Lunas'
                    st.rerun()
                    .
