import sqlite3
import urllib.parse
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
                layanan TEXT NOT NULL DEFAULT 'Cuci Komplit (Rp 6.000/kg)',
                berat INTEGER NOT NULL,
                total INTEGER NOT NULL,
                status TEXT NOT NULL,
                bayar TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                alamat TEXT NOT NULL,
                catatan_cuci TEXT NOT NULL,
                no_wa TEXT NOT NULL
            )
        """)

        # Pastikan kolom layanan ada jika tabel orders dibuat dari versi sebelumnya
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(orders)").fetchall()]
        if "layanan" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN layanan TEXT NOT NULL DEFAULT 'Cuci Komplit (Rp 6.000/kg)'")

        if conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO orders (id, nama, layanan, berat, total, status, bayar) VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    ("INV-01", "Andi", "Cuci Komplit (Rp 6.000/kg)", 3, 18000, "Dicuci", "Lunas"),
                    ("INV-02", "Siti", "Cuci Kering (Rp 4.000/kg)", 5, 20000, "Siap Ambil", "Belum Bayar"),
                    ("INV-03", "Budi", "Cuci Komplit (Rp 6.000/kg)", 4, 24000, "Selesai", "Lunas"),
                ],
            )

        if conn.execute("SELECT COUNT(*) FROM profile").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO profile (id, alamat, catatan_cuci, no_wa) VALUES (?, ?, ?, ?)",
                (1, "Jl. Margonda Raya No. 45, Depok", "Tanpa pewangi, pisah baju putih", "6281234567890"),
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


def fetch_profile():
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        return dict(row) if row else {"alamat": "", "catatan_cuci": "", "no_wa": "6281234567890"}


init_db()
st.title("🧺 Smart Laundry Sederhana")

tab1, tab2, tab3, tab4 = st.tabs(["1. Kasir", "2. Tracking", "3. Riwayat", "4. Akun"])
urutan_status = ["Antrian", "Dicuci", "Siap Ambil", "Selesai"]
layanan_dict = {
    "Cuci Komplit (Rp 6.000/kg)": 6000,
    "Cuci Kering (Rp 4.000/kg)": 4000,
    "Kilat 3 Jam (Rp 10.000/kg)": 10000,
}

# --- TAB 1: KASIR ---
with tab1:
    st.subheader("Input Order Baru")
    nama = st.text_input("Nama Pelanggan")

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
                    "INSERT INTO orders (id, nama, layanan, berat, total, status, bayar) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (inv_id, nama.strip(), pilihan_layanan, berat, total_harga, "Antrian", bayar),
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

# --- TAB 3: RIWAYAT (HISTORY) ---
with tab3:
    col_head, col_btn = st.columns([3, 1])
    with col_head:
        st.subheader("Riwayat Pesanan Selesai")
    with col_btn:
        if st.button("🔄 Refresh", key="refresh_riwayat"):
            st.rerun()

    riwayat_orders = [o for o in fetch_orders() if o["status"] == "Selesai"]
    if not riwayat_orders:
        st.info("Belum ada pesanan yang berstatus Selesai.")
    else:
        for o in riwayat_orders:
            total_rp = f"Rp {o['total']:,}".replace(",", ".")
            st.markdown(f"**{o['id']} - {o['nama']}** | {o['layanan']} ({o['berat']} kg) — **{total_rp}**")
            st.caption(f"Status: {o['status']} | Pembayaran: {o['bayar']}")

            c1, c2 = st.columns(2)
            with c1:
                if st.button("🔁 Pesan Ulang", key=f"ulang_{o['id']}"):
                    layanan_lama = o["layanan"] if o["layanan"] in layanan_dict else list(layanan_dict.keys())[0]
                    harga_lama = layanan_dict[layanan_lama]
                    berat_lama = int(o["berat"])
                    total_baru = harga_lama * berat_lama
                    inv_baru = next_inv_id()
                    with get_conn() as conn:
                        conn.execute(
                            "INSERT INTO orders (id, nama, layanan, berat, total, status, bayar) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (inv_baru, o["nama"], layanan_lama, berat_lama, total_baru, "Antrian", "Belum Bayar"),
                        )
                        conn.commit()
                    st.success(f"Pesanan ulang dibuat dengan ID {inv_baru} (Status: Antrian).")
                    st.rerun()

            with c2:
                with st.popover("🧾 Struk Digital"):
                    st.markdown("### 🧾 STRUK DIGITAL SMART LAUNDRY")
                    st.write(f"**No. Invoice:** {o['id']}")
                    st.write(f"**Pelanggan:** {o['nama']}")
                    st.write(f"**Layanan:** {o['layanan']}")
                    st.write(f"**Berat:** {o['berat']} kg")
                    st.write(f"**Total Bayar:** {total_rp}")
                    st.write(f"**Status Pembayaran:** {o['bayar']}")
                    st.write(f"**Status Cucian:** {o['status']}")

            st.divider()

# --- TAB 4: AKUN (PROFILE) ---
with tab4:
    st.subheader("Profil & Preferensi Pelanggan")
    profil = fetch_profile()

    with st.form("form_profil"):
        alamat_input = st.text_area("Alamat Antar-Jemput Pakaian", value=profil["alamat"])
        catatan_input = st.text_input(
            "Catatan Cuci (Preferensi Khusus)",
            value=profil["catatan_cuci"],
            placeholder="Contoh: tanpa pewangi, pisah baju putih",
        )
        no_wa_input = st.text_input("Nomor WhatsApp Admin (format: 628...)", value=profil["no_wa"])
        simpan_profil = st.form_submit_button("Simpan Profil")

    if simpan_profil:
        no_wa_bersih = "".join(ch for ch in no_wa_input if ch.isdigit()) or "6281234567890"
        with get_conn() as conn:
            conn.execute(
                "UPDATE profile SET alamat = ?, catatan_cuci = ?, no_wa = ? WHERE id = 1",
                (alamat_input.strip(), catatan_input.strip(), no_wa_bersih),
            )
            conn.commit()
        st.success("Profil dan catatan cuci berhasil disimpan!")
        st.rerun()

    st.divider()
    st.markdown("**Ringkasan Tersimpan**")
    st.write(f"📍 **Alamat:** {profil['alamat'] or '-'}")
    st.write(f"🧼 **Catatan Cuci:** {profil['catatan_cuci'] or '-'}")

    pesan_bantuan = urllib.parse.quote(
        f"Halo Admin Smart Laundry, saya butuh bantuan.\n"
        f"Alamat: {profil['alamat']}\n"
        f"Catatan Cuci: {profil['catatan_cuci']}"
    )
    wa_url = f"https://wa.me/{profil['no_wa']}?text={pesan_bantuan}"
    st.link_button("💬 Bantuan via WhatsApp Admin", wa_url)
