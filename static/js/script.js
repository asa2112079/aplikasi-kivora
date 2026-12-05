// ===== Tampilkan / sembunyikan password =====
document.querySelectorAll('.pw-toggle').forEach(function (btn) {
  btn.addEventListener('click', function () {
    var input = document.getElementById(btn.dataset.target);
    var icon = btn.querySelector('i');
    var show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    icon.className = show ? 'fa-solid fa-eye-slash' : 'fa-solid fa-eye';
  });
});

// ===== Sidebar versi mobile =====
var sidebar = document.getElementById('sidebar');
var overlay = document.getElementById('overlay');
var hamburger = document.getElementById('hamburger');
function toggleSidebar() {
  sidebar.classList.toggle('open');
  overlay.classList.toggle('show');
}
if (hamburger) { hamburger.addEventListener('click', toggleSidebar); }
if (overlay) { overlay.addEventListener('click', toggleSidebar); }

// ===== Jam dan tanggal =====
var clockEl = document.getElementById('clock');
var dateEl = document.getElementById('date');
function updateClock() {
  var now = new Date();
  if (clockEl) {
    clockEl.textContent = now.toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' }).replace(/\./g, ':');
  }
  if (dateEl) {
    dateEl.textContent = now.toLocaleDateString('id-ID', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  }
}
if (clockEl || dateEl) { updateClock(); setInterval(updateClock, 1000); }

// ===== Tutup pesan notifikasi =====
document.querySelectorAll('.alert .close').forEach(function (b) {
  b.addEventListener('click', function () { b.parentElement.remove(); });
});
setTimeout(function () {
  document.querySelectorAll('.alert.success').forEach(function (a) { a.remove(); });
}, 5000);

// ===== Konfirmasi hapus =====
document.querySelectorAll('form[data-confirm]').forEach(function (f) {
  f.addEventListener('submit', function (e) {
    if (!confirm(f.dataset.confirm)) { e.preventDefault(); }
  });
});

// ===== Filter otomatis (status) =====
document.querySelectorAll('[data-autosubmit]').forEach(function (el) {
  el.addEventListener('change', function () { el.form.submit(); });
});

// ===== Laporan: bulan dan rentang tanggal saling menggantikan =====
var bulan = document.getElementById('bulan');
var tglAwal = document.getElementById('tgl_awal');
var tglAkhir = document.getElementById('tgl_akhir');
if (bulan && tglAwal && tglAkhir) {
  bulan.addEventListener('input', function () {
    if (bulan.value) { tglAwal.value = ''; tglAkhir.value = ''; }
  });
  [tglAwal, tglAkhir].forEach(function (el) {
    el.addEventListener('input', function () { if (el.value) { bulan.value = ''; } });
  });
}

// ===== Validasi sisi klien: waktu selesai > waktu mulai =====
var formKegiatan = document.getElementById('form-kegiatan');
if (formKegiatan) {
  formKegiatan.addEventListener('submit', function (e) {
    var m = formKegiatan.waktu_mulai.value;
    var s = formKegiatan.waktu_selesai.value;
    if (m && s && s <= m) {
      e.preventDefault();
      alert('Waktu selesai harus setelah waktu mulai.');
    }
  });
}

// ===== Grafik dashboard (Chart.js) =====
var canvas = document.getElementById('chartAktivitas');
if (canvas && window.Chart && window.CHART_DATA) {
  new Chart(canvas, {
    type: 'bar',
    data: {
      labels: window.CHART_DATA.labels,
      datasets: [{
        label: 'Jumlah kegiatan',
        data: window.CHART_DATA.values,
        backgroundColor: '#f4a8c0',
        hoverBackgroundColor: '#c97b93',
        borderRadius: 8
      }]
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, ticks: { stepSize: 1, precision: 0 }, grid: { color: '#f5e3ea' } },
        x: { grid: { display: false } }
      }
    }
  });
}

// ===== Reset password siswa: minta password baru lewat kotak dialog =====
document.querySelectorAll('form[data-prompt]').forEach(function (f) {
  f.addEventListener('submit', function (e) {
    var val = prompt(f.dataset.promptText);
    if (!val) { e.preventDefault(); return; }
    f.elements[f.dataset.prompt].value = val;
  });
});
