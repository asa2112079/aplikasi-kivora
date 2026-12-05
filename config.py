"""Konfigurasi aplikasi (dipisah dari kode utama).

Ubah nilai di bawah sesuai MySQL di komputer Anda.
Default XAMPP: user = root, password kosong.
"""
import os

# Kunci rahasia untuk session. GANTI dengan teks acak milik Anda sendiri.
SECRET_KEY = os.environ.get("SECRET_KEY", "ganti-dengan-teks-rahasia-anda-yang-panjang")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", "3306")),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),   # isi jika MySQL Anda memakai password
    "database": os.environ.get("DB_NAME", "db_kegiatan_pkl"),
    "charset": "utf8mb4",
}

# Akun awal yang dibuat otomatis jika tabel users masih kosong
# (hanya ada 2 peran: "guru" dan "siswa")
DEFAULT_USERS = [
    {"role": "guru", "nama_lengkap": "Guru Pembimbing", "username": "guru", "password": "guru123",
     "kelas": "", "jurusan": "", "sekolah": "SMK Contoh Negeri 1"},
    {"role": "siswa", "nama_lengkap": "Siswa Contoh", "username": "siswa", "password": "siswa123",
     "kelas": "XII", "jurusan": "Rekayasa Perangkat Lunak", "sekolah": "SMK Contoh Negeri 1"},
]

PER_PAGE = 10  # jumlah baris data per halaman
