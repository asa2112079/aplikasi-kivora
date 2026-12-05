-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Waktu pembuatan: 05 Des 2026 pada 07.22
-- Versi server: 10.4.32-MariaDB
-- Versi PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `db_kegiatan_pkl`
--

-- --------------------------------------------------------

--
-- Struktur dari tabel `kegiatan`
--

CREATE TABLE `kegiatan` (
  `id` int(11) NOT NULL,
  `user_id` int(11) NOT NULL,
  `tanggal` date NOT NULL,
  `nama_kegiatan` varchar(150) NOT NULL,
  `deskripsi` text DEFAULT NULL,
  `waktu_mulai` time NOT NULL,
  `waktu_selesai` time NOT NULL,
  `status` enum('Selesai','Berlangsung') NOT NULL DEFAULT 'Berlangsung',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data untuk tabel `kegiatan`
--

INSERT INTO `kegiatan` (`id`, `user_id`, `tanggal`, `nama_kegiatan`, `deskripsi`, `waktu_mulai`, `waktu_selesai`, `status`, `created_at`) VALUES
(1, 5, '2026-12-05', 'membuat navbar menggunakan html', 'berhasil membuat navbar dgn baik', '08:00:00', '11:00:00', 'Selesai', '2026-12-04 10:35:14'),
(2, 5, '2026-10-14', 'membuat rumus excel', '', '08:00:00', '13:02:00', 'Selesai', '2026-12-05 05:48:06');

-- --------------------------------------------------------

--
-- Struktur dari tabel `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `nama_lengkap` varchar(100) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `role` enum('guru','siswa') NOT NULL DEFAULT 'siswa',
  `kelas` varchar(30) DEFAULT '',
  `jurusan` varchar(100) DEFAULT '',
  `sekolah` varchar(150) DEFAULT '',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

--
-- Dumping data untuk tabel `users`
--

INSERT INTO `users` (`id`, `nama_lengkap`, `username`, `password_hash`, `role`, `kelas`, `jurusan`, `sekolah`, `created_at`) VALUES
(4, 'Guru Pembimbing', 'GuruRPL', 'scrypt:32768:8:1$Rc3x8KsuFBzIelKw$583cfb7e2de9355970981d84cb4a9771a67d15a395c88b02c227c7b0d8ab7e0cce7f0d3059151f7f2b0dde610f3336b6aa76bd51eb8c867834a6425d0f146c1a', 'guru', 'XII', 'Rekayasa Perangkat Lunak', 'smkn 1 karang baru', '2026-12-22 10:25:00'),
(5, 'siswa', 'siswaaa', 'scrypt:32768:8:1$PX0EIGJzy3z3YlRM$c37b705590bdc5fbc8c44a4237a587aa77412f59c4818f8bd92b26cb408432a564fb302ac3409e73081813b45b7ba1ba9527c8ddbac1c633eecc798a8cd1d12c', 'siswa', 'XII', 'rekayasa perangkat lunak', 'smkn 1 karang baru', '2026-12-14 10:28:30'),
(6, 'tain siddik', 'tain', 'scrypt:32768:8:1$6bWNvH84ZALQholj$590eb9ef404bdfebfea8dc2b4693695ef81b32c26b4ff04f636969bb6ba0b0394beede00d5a80ec65efc9652423b2a93c57d6a0cbbd5f0df3c7706f73958b5cf', 'siswa', '5', 'rekayasa perangkat lunak', 'smkn 1 karang baru', '2026-12-04 10:37:49');

--
-- Indexes for dumped tables
--

--
-- Indeks untuk tabel `kegiatan`
--
ALTER TABLE `kegiatan`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_user_tanggal` (`user_id`,`tanggal`);

--
-- Indeks untuk tabel `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `username` (`username`);

--
-- AUTO_INCREMENT untuk tabel yang dibuang
--

--
-- AUTO_INCREMENT untuk tabel `kegiatan`
--
ALTER TABLE `kegiatan`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT untuk tabel `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

--
-- Ketidakleluasaan untuk tabel pelimpahan (Dumped Tables)
--

--
-- Ketidakleluasaan untuk tabel `kegiatan`
--
ALTER TABLE `kegiatan`
  ADD CONSTRAINT `fk_kegiatan_user` FOREIGN KEY (`user_id`) REFERENCES `users` (`id`) ON DELETE CASCADE ON UPDATE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
