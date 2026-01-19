import sys
import requests
import matplotlib
matplotlib.use("QtAgg")
import matplotlib.pyplot as plt

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QAbstractItemView,
    QLabel, QComboBox, QSpinBox, QFormLayout,QGroupBox, QDateEdit
)
from PyQt6.QtGui import QIntValidator
from PyQt6.QtCore import QDate
from datetime import date

# ================== KONFIGURASI SUPABASE ==================
API_URL = "https://dzbpojayqnqunyoknjwk.supabase.co"
STOK_URL = f"{API_URL}/rest/v1/stok_harian"

BAHAN_URL = f"{API_URL}/rest/v1/bahan"
API_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6ImR6YnBvamF5cW5xdW55b2tuandrIiwicm9sZSI6ImFub24iLCJpYXQiOjE3Njc2MTM4NTYsImV4cCI6MjA4MzE4OTg1Nn0.zLU9Po8zMU4faRCa4AY3tbac8EKkejcQo8xkIoLe0Bw"

HEADERS = {
    "apikey": API_KEY,
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
    "Prefer": "return=representation"
}

# ================== APLIKASI ==================
class InventoryApp(QWidget):
    def __init__(self):
        super().__init__()

        # ===== STYLE ORANGE CERAH =====
        self.setStyleSheet("""
        /* ===== BACKGROUND UTAMA ===== */
        QWidget {
            background-color: #f39c12;   /* ORANGE CERAH */
            color: #2c2c2c;
            font-size: 12px;
            font-family: Segoe UI;
        }

        /* ===== PANEL PUTIH (TABLE, GROUP, FORM) ===== */
        QTableWidget,
        QGroupBox,
        QLineEdit,
        QSpinBox,
        QComboBox,
        QDateEdit {
            background-color: #ffffff;
            color: #2c2c2c;
            border-radius: 6px;
        }

        /* ===== INPUT ===== */
        QLineEdit, QSpinBox, QComboBox, QDateEdit {
            border: 1px solid #f39c12;
            padding: 6px;
        }

        QLineEdit:focus, QSpinBox:focus, QComboBox:focus, QDateEdit:focus {
            border: 2px solid #e67e22;
        }

        /* ===== BUTTON ===== */
        QPushButton {
            background-color: #ffffff;
            color: #f39c12;
            border: 2px solid #ffffff;
            border-radius: 8px;
            padding: 8px;
            min-height: 34px;
            font-weight: bold;
        }

        QPushButton:hover {
            background-color: #ffe0b2;
        }

        QPushButton:pressed {
            background-color: #ffd180;
        }

        /* ===== TABLE ===== */
        QTableWidget {
            gridline-color: #f5b041;
        }

        QTableWidget::item {
            padding: 6px;
        }

        QTableWidget::item:selected {
            background-color: #f39c12;
            color: #ffffff;
        }

        /* ===== HEADER TABLE ===== */
        QHeaderView::section {
            background-color: #f39c12;
            color: #ffffff;
            padding: 6px;
            border: none;
            font-weight: bold;
        }

        /* ===== GROUP BOX TITLE ===== */
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 6px;
            font-weight: bold;
        }
        """)


        self.setWindowTitle("Inventory Wedang Tanjak")
        self.resize(900, 600)

        layout = QVBoxLayout(self)

        self.build_inventory_ui(layout)
        self.build_transaksi_ui(layout)

        # SIGNAL
        self.btn_add.clicked.connect(self.save_stok)
        self.btn_today.clicked.connect(self.load_today)
        self.btn_all.clicked.connect(self.load_data)
        self.search_input.textChanged.connect(self.search_data)

        self.load_data()

    def build_inventory_ui(self, layout):
        title = QLabel("DATA STOK BAHAN")
        title.setStyleSheet("font-weight: bold; font-size: 16px;")
        layout.addWidget(title)

        # SEARCH
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Cari nama bahan")
        layout.addWidget(self.search_input)

        # FORM
        form = QHBoxLayout()

        self.input_nama = QLineEdit()
        self.input_nama.setPlaceholderText("Nama Bahan")
        self.input_nama.setReadOnly(True)

        self.input_stok = QLineEdit()
        self.input_stok.setPlaceholderText("Stok Sisa")
        self.input_stok.setValidator(QIntValidator(0, 1_000_000))

        form.addWidget(self.input_nama)
        form.addWidget(self.input_stok)
        layout.addLayout(form)

        # BUTTON
        btn = QHBoxLayout()
        self.btn_add = QPushButton("Update")
        self.btn_today = QPushButton("Data Hari Ini")
        self.btn_all = QPushButton("Semua Data")

        btn.addWidget(self.btn_add)
        btn.addWidget(self.btn_today)
        btn.addWidget(self.btn_all)
        layout.addLayout(btn)

        # TABLE
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Tanggal", "Nama Bahan", "Stok Sisa"]
        )
        self.table.setColumnHidden(0, True)
        self.table.horizontalHeader().setStretchLastSection(True)
        #self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        #self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.table.itemSelectionChanged.connect(self.fill_form_from_table)

        layout.addWidget(self.table)

    def build_transaksi_ui(self, layout):
        group = QGroupBox("Transaksi Menu")
        form = QFormLayout()
        h = QHBoxLayout()

        self.input_tanggal = QDateEdit()
        self.input_tanggal.setCalendarPopup(True)
        self.input_tanggal.setDate(QDate.currentDate())

        self.combo_menu = QComboBox()
        self.combo_menu.addItem("Tolak Angin", "c96bc566-2556-42b3-b979-e5aac9d9e6b1")
        self.combo_menu.addItem("Teh Mint", "745a2d93-aaed-44a6-b115-7e6232009886")

        self.spin_jumlah = QSpinBox()
        self.spin_jumlah.setRange(1, 50)

        # === BUTTON ===
        self.btn_simpan_transaksi = QPushButton("Simpan Transaksi")
        self.btn_total = QPushButton("Total Menu")
        self.btn_grafik = QPushButton("Grafik")

        self.btn_simpan_transaksi.clicked.connect(self.simpan_transaksi)
        self.btn_total.clicked.connect(self.show_total_menu)
        self.btn_grafik.clicked.connect(self.show_grafik_tanggal)

        # === FORM INPUT ===
        form = QFormLayout()
        form.addRow("Tanggal", self.input_tanggal)
        form.addRow("Menu", self.combo_menu)
        form.addRow("Jumlah", self.spin_jumlah)

        # === LAYOUT TOMBOL (SEJAJAR) ===
        btn_layout = QHBoxLayout()
        btn_layout.addWidget(self.btn_simpan_transaksi)
        btn_layout.addWidget(self.btn_total)
        btn_layout.addWidget(self.btn_grafik)

        # === MASUKKAN KE LAYOUT UTAMA ===
        layout.addLayout(form)
        layout.addLayout(btn_layout)

    def simpan_transaksi(self):
        
        try:
            tanggal = self.input_tanggal.date().toString("yyyy-MM-dd")
            menu_id = self.combo_menu.currentData()
            jumlah = self.spin_jumlah.value()

            if not menu_id or jumlah <= 0:
                QMessageBox.warning(self, "Peringatan", "Data transaksi belum lengkap")
                return

            payload = {
                "tanggal": tanggal,
                "menu_id": menu_id,
                "jumlah": jumlah
            }

            res = requests.post(
                f"{API_URL}/rest/v1/transaksi_menu",
                headers=HEADERS,
                json=payload
            )

            if res.status_code in (200, 201):
                QMessageBox.information(self, "Sukses", "Transaksi berhasil disimpan")
                self.load_data()
            else:
                QMessageBox.warning(self, "Error", res.text)

        except Exception as e:
            QMessageBox.critical(self, "Crash", str(e))

    def show_total_menu(self):
        url = f"{API_URL}/rest/v1/transaksi_menu?select=menu(nama_menu),jumlah"

        res = requests.get(url, headers=HEADERS)

        if res.status_code != 200:
            QMessageBox.warning(self, "Error", res.text)
            return

        data = res.json()
        total = {}

        for item in data:
            nama = item["menu"]["nama_menu"]
            jumlah = item["jumlah"]
            total[nama] = total.get(nama, 0) + jumlah

        if not total:
            QMessageBox.information(self, "Info", "Belum ada transaksi")
            return

        teks = ""
        for menu, jml in total.items():
            teks += f"{menu} : {jml}\n"

        QMessageBox.information(self, "Total Menu Terjual", teks)


    # ================== LOAD DATA ==================
    def load_data(self):
        url = (
            f"{STOK_URL}"
            "?select=id,tanggal,stok_sisa,bahan(nama_bahan,satuan)"
            "&order=tanggal.desc"

        )

        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            self.fill_table(response.json())
        else:
            QMessageBox.warning(self, "Error", response.text)

    def load_today(self):
        today = date.today().isoformat()
        url = (
            f"{STOK_URL}"
            "?select=id,tanggal,stok_sisa,bahan(nama_bahan)"
            f"&tanggal=eq.{today}"
        )
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            self.fill_table(response.json())


    # ================== SEARCH ==================
    def search_data(self, keyword):
        if not keyword:
            self.load_data()
            return

        url = (
            f"{STOK_URL}"
            "?select=id,tanggal,stok_sisa,bahan(nama_bahan)"
            f"&bahan.nama_bahan=ilike.%{keyword}%"
            "&order=tanggal.desc"

        )

        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            self.fill_table(response.json())

    # ================== FILL TABLE ==================
    def fill_table(self, data):
        
        self.table.setRowCount(0)

        for row, item in enumerate(data):
            self.table.insertRow(row)

            nama = "-"
            satuan = "-"

            if item.get("bahan"):
                nama = item["bahan"].get("nama_bahan", "-")
                satuan = item["bahan"].get("satuan", "-")

            self.table.setItem(row, 0, QTableWidgetItem(item["id"]))
            self.table.setItem(row, 1, QTableWidgetItem(item["tanggal"]))
            self.table.setItem(row, 2, QTableWidgetItem(nama))
            self.table.setItem(
                row, 3,
                QTableWidgetItem(f"{item['stok_sisa']} {satuan}")
            )

    def fill_form_from_table(self):
        row = self.table.currentRow()
        if row < 0:
            return

        nama_bahan = self.table.item(row, 2).text()
        stok_sisa = self.table.item(row, 3).text()

        self.input_nama.setText(nama_bahan)
        self.input_stok.setText(stok_sisa)

    # ================== ADD DATA ==================
    def save_stok(self):
        try:
            nama = self.input_nama.text().strip()
            stok = self.input_stok.text().strip()
            tanggal = date.today().isoformat()

            if not nama or not stok:
                QMessageBox.warning(self, "Peringatan", "Lengkapi data")
                return

            # Cari ID bahan
            url_bahan = f"{BAHAN_URL}?nama_bahan=eq.{nama}"
            res = requests.get(url_bahan, headers=HEADERS).json()

            if not res:
                QMessageBox.warning(self, "Error", "Bahan tidak ditemukan")
                return

            bahan_id = res[0]["id"]

            # Cek stok hari ini
            url_check = f"{STOK_URL}?tanggal=eq.{tanggal}&bahan_id=eq.{bahan_id}"
            cek = requests.get(url_check, headers=HEADERS).json()

            if cek:
                requests.patch(
                    url_check,
                    json={"stok_sisa": int(stok)},
                    headers=HEADERS
                )
            else:
                requests.post(
                    STOK_URL,
                    json={
                        "tanggal": tanggal,
                        "bahan_id": bahan_id,
                        "stok_sisa": int(stok)
                    },
                    headers=HEADERS
                )

            QMessageBox.information(self, "Sukses", "Stok berhasil diperbarui")
            self.load_data()

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def show_grafik_tanggal(self):
        try:
            # ambil bulan & tahun dari input tanggal
            qdate = self.input_tanggal.date()
            tahun = qdate.year()
            bulan = qdate.month()

            # range tanggal 1 - 31 (aman, nanti yang kosong nol)
            tanggal_list = [f"{tahun}-{bulan:02d}-{i:02d}" for i in range(1, 32)]

            url = (
                f"{API_URL}/rest/v1/transaksi_menu"
                f"?select=tanggal,jumlah,menu(nama_menu)"
                f"&tanggal=gte.{tahun}-{bulan:02d}-01"
                f"&tanggal=lte.{tahun}-{bulan:02d}-31"
            )

            res = requests.get(url, headers=HEADERS)
            data = res.json()

            if not data:
                QMessageBox.information(self, "Info", "Tidak ada data transaksi")
                return

            # struktur penampung
            menu_names = set()
            hasil = {}

            for tgl in tanggal_list:
                hasil[tgl] = {}

            for item in data:
                tgl = item["tanggal"]
                menu = item["menu"]["nama_menu"]
                jumlah = item["jumlah"]

                menu_names.add(menu)
                hasil[tgl][menu] = hasil[tgl].get(menu, 0) + jumlah

            menu_names = sorted(menu_names)

            # data per menu
            values = {}
            for menu in menu_names:
                values[menu] = [
                    hasil[tgl].get(menu, 0) for tgl in tanggal_list
                ]

            # ===== PLOT =====
            import matplotlib.pyplot as plt
            import numpy as np

            x = np.arange(len(tanggal_list))
            width = 0.8 / len(menu_names)

            plt.figure(figsize=(12, 6))

            for i, menu in enumerate(menu_names):
                plt.bar(
                    x + i * width,
                    values[menu],
                    width=width,
                    label=menu
                )

            plt.xticks(x + width, [t[-2:] for t in tanggal_list], rotation=45)
            plt.xlabel("Tanggal")
            plt.ylabel("Jumlah Terjual")
            plt.title(f"Grafik Penjualan Menu {bulan:02d}-{tahun}")
            plt.legend()
            plt.tight_layout()
            plt.show(block=False)  # ⬅️ PENTING BIAR TIDAK CLOSE

        except Exception as e:
            QMessageBox.critical(self, "Error Grafik", str(e))



# ================== TRANSAKSI MENU ==================
class TransaksiMenuApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # ===== FORM TRANSAKSI =====
        form_layout = QHBoxLayout()

        self.menu_combo = QComboBox()
        self.menu_combo.addItem("Tolak Angin", "c96bc566-2556-42b3-b979-e5aac9d9e6b1")
        self.menu_combo.addItem("Teh Mint", "745a2d93-aaed-44a6-b115-7e6232009886")


        self.tanggal_input = QDateEdit()
        self.tanggal_input.setDate(QDate.currentDate())
        self.tanggal_input.setCalendarPopup(True)

        self.jumlah_spin = QSpinBox()
        self.jumlah_spin.setMinimum(1)
        self.jumlah_spin.setMaximum(100)

        self.simpan_btn = QPushButton("Simpan Transaksi")

        form_layout.addWidget(QLabel("Menu"))
        form_layout.addWidget(self.menu_combo)
        form_layout.addWidget(QLabel("Tanggal"))
        form_layout.addWidget(self.tanggal_input)
        form_layout.addWidget(QLabel("Jumlah Cup"))
        form_layout.addWidget(self.jumlah_spin)
        form_layout.addWidget(self.simpan_btn)

        # ===== TABEL TRANSAKSI =====
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([
            "Tanggal", "Menu", "Jumlah", "Status"
        ])

        layout.addLayout(form_layout)

# ================== MAIN ==================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = InventoryApp()
    window.show()
    sys.exit(app.exec())
