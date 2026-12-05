# Kegiatan Selama PKL

Aplikasi web (Flask + MySQL) untuk mencatat, mengelola, dan melaporkan kegiatan PKL.

## Cara menjalankan

1. Nyalakan MySQL (XAMPP -> Start MySQL).
2. Impor `database.sql` lewat phpMyAdmin (http://localhost/phpmyadmin -> tab Import).
3. Buka folder ini di VS Code, lalu di terminal:

```bash
python -m venv venv
venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```

4. Buka http://127.0.0.1:5000

Hanya ada 2 peran. Akun awal dibuat otomatis saat pertama kali dijalankan:

| Peran | Username | Password   | Hak akses                                                                                                              |
| ----- | -------- | ---------- | ---------------------------------------------------------------------------------------------------------------------- |
| Guru  | `guru`   | `guru123`  | Melihat kegiatan semua siswa (hanya lihat), laporan per siswa/semua, kelola akun siswa (tambah, reset password, hapus) |
| Siswa | `siswa`  | `siswa123` | Tambah, ubah, hapus kegiatan miliknya sendiri, laporan miliknya, profil                                                |

Segera ganti password lewat menu Profil.

### Jika database lama sudah terlanjur diimpor (versi tanpa peran)

Jalankan di phpMyAdmin (tab SQL), lalu hapus semua isi tabel `users` agar akun awal dibuat ulang:

```sql
USE db_kegiatan_pkl;
ALTER TABLE users ADD COLUMN role ENUM('guru','siswa') NOT NULL DEFAULT 'siswa' AFTER password_hash;
DELETE FROM users;
```

Atau lebih mudah: hapus database `db_kegiatan_pkl` lalu impor ulang `database.sql`.

## Pengaturan database

Edit `config.py` (host, user, password MySQL). Default XAMPP: user `root`, password kosong.
