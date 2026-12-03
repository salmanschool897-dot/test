import sqlite3
import streamlit as st

st.set_page_config(page_title="Smart Laundry Sederhana", layout="centered")
DB_NAME = "smart_laundry.db"


def get_conn():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                nama TEXT NOT NULL,
                berat INTEGER NOT NULL,
                total INTEGER NOT NULL,
                status TEXT NOT NULL,
                bayar TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS mesin (
                nama TEXT PRIMARY KEY,
                aktif INTEGER NOT NULL,
                sisa_menit INTEGER NOT NULL,
                suhu TEXT NOT NULL
            )
        """)

        if conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO orders (id, nama, berat, total, status, bayar) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("INV-01", "Andi", 3, 18000, "Dicuci", "Lunas"),
                    ("INV-02", "Siti", 5, 20000, "Siap Ambil", "Belum Bayar"),
                ],
            )

        if conn.execute("SELECT COUNT(*) FROM mesin").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO mesin (nama, aktif, sisa_menit, suhu) VALUES (?, ?, ?, ?)",
                [
                    ("Mesin 01", 1, 25, "32°C"),
                    ("Mesin 02", 0, 0, "28°C"),
                    ("Mesin 03", 1, 12, "35°C"),
                    ("Mesin 04", 0, 0, "27°C"),
                ],
            )
        conn.commit()


def next_inv_id():
    with get_conn() as conn:
        rows = conn.execute("SELECT id FROM orders").fetchall()
    nums = []
    for r in rows:
        try:
            nums.append(int(r["id"].split("-")[1]))
        except (IndexError, ValueError):
            pass
    return f"INV-{max(nums, default=0) + 1:02d}"


def fetch_orders():
    with get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM orders").fetchall()]


def fetch_mesin():
    with get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM mesin ORDER BY nama").fetchall()]


init_db()
st.title("🧺 Smart Laundry Sederhana")

tab1, tab2, tab3, tab4 = st.tabs(["1. Kasir", "2. Tracking", "3. Mesin IoT", "4. Laporan"])
urutan_status = ["Antrian", "Dicuci", "Siap Ambil", "Selesai"]

# --- TAB 1: KASIR ---
with tab1:
    st.subheader("Input Order Baru")
    nama = st.text_input("Nama Pelanggan")

    layanan_dict = {
        "Cuci Komplit (Rp 6.000/kg)": 6000,
        "Cuci Kering (Rp 4.000/kg)": 4000,
        "Kilat 3 Jam (Rp 10.000/kg)": 10000,
    }
    pilihan_layanan = st.selectbox("Pilih Layanan", list(layanan_dict.keys()))
    harga_per_kg = layanan_dict[pilihan_layanan]

    berat = st.number_input("Berat (Kg)", min_value=1, value=1)
    bayar = st.selectbox("Status Pembayaran", ["Lunas", "Belum Bayar"])

    total_harga = harga_per_kg * berat
    st.info(f"Total Harga: **Rp {total_harga:,}".replace(",", ".") + "**")

    if st.button("Simpan Order"):
        if not nama.strip():
            st.warning("Nama pelanggan harus diisi!")
        else:
            inv_id = next_inv_id()
            with get_conn() as conn:
                conn.execute(
                    "INSERT INTO orders (id, nama, berat, total, status, bayar) VALUES (?, ?, ?, ?, ?, ?)",
                    (inv_id, nama.strip(), berat, total_harga, "Antrian", bayar),
                )
                conn.commit()
            st.success(f"Order {inv_id} berhasil disimpan ke database!")
            st.rerun()

# --- TAB 2: TRACKING ---
with tab2:
    col_head, col_btn = st.columns([3, 1])
    with col_head:
        st.subheader("Status & Tracking Cucian")
    with col_btn:
        if st.button("🔄 Refresh", key="refresh_tracking"):
            st.rerun()

    orders = fetch_orders()
    if not orders:
        st.info("Belum ada order.")
    else:
        for o in orders:
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{o['id']} - {o['nama']}** ({o['berat']} kg)")
                st.write(f"Status: **{o['status']}** | Bayar: {o['bayar']}")
            with col2:
                idx_sekarang = urutan_status.index(o["status"])
                if idx_sekarang < len(urutan_status) - 1:
                    if st.button("Proses Lanjut", key=f"track_{o['id']}"):
                        status_baru = urutan_status[idx_sekarang + 1]
                        with get_conn() as conn:
                            conn.execute(
                                "UPDATE orders SET status = ? WHERE id = ?",
                                (status_baru, o["id"]),
                            )
                            conn.commit()
                        st.rerun()
                else:
                    st.write("Selesai ✅")
            st.divider()

# --- TAB 3: MESIN IoT ---
with tab3:
    st.subheader("Monitoring Mesin Cuci (IoT)")
    mesin_list = fetch_mesin()
    cols = st.columns(2)
    for i, m in enumerate(mesin_list):
        with cols[i % 2]:
            aktif = bool(m["aktif"])
            st.markdown(f"### {m['nama']}")
            status_teks = "🟢 BERJALAN" if aktif else "⚪ STANDBY"
            st.write(f"Status: {status_teks}")
            st.write(f"Sisa Waktu: {m['sisa_menit']} min | Suhu: {m['suhu']}")

            label_btn = "Matikan" if aktif else "Mulai Cuci"
            if st.button(label_btn, key=f"mesin_{m['nama']}"):
                aktif_baru = 0 if aktif else 1
                sisa_baru = 45 if aktif_baru == 1 else 0
                suhu_baru = "34°C" if aktif_baru == 1 else "28°C"
                with get_conn() as conn:
                    conn.execute(
                        "UPDATE mesin SET aktif = ?, sisa_menit = ?, suhu = ? WHERE nama = ?",
                        (aktif_baru, sisa_baru, suhu_baru, m["nama"]),
                    )
                    conn.commit()
                st.rerun()
            st.divider()

# --- TAB 4: LAPORAN ---
with tab4:
    col_head, col_btn = st.columns([3, 1])
    with col_head:
        st.subheader("Laporan Pemasukan")
    with col_btn:
        if st.button("🔄 Refresh", key="refresh_laporan"):
            st.rerun()

    orders = fetch_orders()
    total_lunas = sum(o["total"] for o in orders if o["bayar"] == "Lunas")
    total_piutang = sum(o["total"] for o in orders if o["bayar"] == "Belum Bayar")

    c1, c2 = st.columns(2)
    c1.metric("Total Lunas", f"Rp {total_lunas:,}".replace(",", "."))
    c2.metric("Belum Bayar", f"Rp {total_piutang:,}".replace(",", "."))

    st.divider()
    st.write("### Daftar Transaksi")
    for o in orders:
        col1, col2 = st.columns([3, 1])
        with col1:
            st.text(f"{o['id']} | {o['nama']} | Rp {o['total']:,} | {o['bayar']}")
        with col2:
            if o["bayar"] == "Belum Bayar":
                if st.button("Lunasi", key=f"lunas_{o['id']}"):
                    with get_conn() as conn:
                        conn.execute(
                            "UPDATE orders SET bayar = ? WHERE id = ?",
                            ("Lunas", o["id"]),
                        )
                        conn.commit()
                    st.rerun()
