"""Aplikasi "Kegiatan Selama PKL" - Flask + MySQL."""
import io
import secrets
from datetime import date, datetime, timedelta
from functools import wraps

import mysql.connector
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import config

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

STATUS_LIST = ("Selesai", "Berlangsung")
NAMA_BULAN = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
              "Agustus", "September", "Oktober", "November", "Desember"]


# ------------------------------------------------------------------
# Koneksi database
# ------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = mysql.connector.connect(**config.DB_CONFIG)
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, params=(), one=False):
    """SELECT dengan parameterized query (aman dari SQL Injection)."""
    cur = get_db().cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    rows = [fix_row(r) for r in rows]
    return (rows[0] if rows else None) if one else rows


def execute(sql, params=()):
    """INSERT / UPDATE / DELETE dengan parameterized query."""
    db = get_db()
    cur = db.cursor()
    cur.execute(sql, params)
    db.commit()
    last_id, affected = cur.lastrowid, cur.rowcount
    cur.close()
    return last_id, affected


def fix_row(row):
    """Ubah tipe TIME (timedelta) dari MySQL menjadi teks 'HH:MM'."""
    for key, val in row.items():
        if isinstance(val, timedelta):
            total = int(val.total_seconds())
            row[key] = f"{total // 3600:02d}:{(total % 3600) // 60:02d}"
    return row


def ensure_default_users():
    """Buat akun awal (1 guru + 1 siswa) jika tabel users masih kosong."""
    with app.app_context():
        row = query("SELECT COUNT(*) AS n FROM users", one=True)
        if row["n"] == 0:
            for d in config.DEFAULT_USERS:
                execute(
                    "INSERT INTO users (nama_lengkap, username, password_hash, role, kelas, jurusan, sekolah)"
                    " VALUES (%s, %s, %s, %s, %s, %s, %s)",
                    (d["nama_lengkap"], d["username"], generate_password_hash(d["password"]),
                     d["role"], d["kelas"], d["jurusan"], d["sekolah"]),
                )
                print(f"[INFO] Akun {d['role']} dibuat -> username: {d['username']} | password: {d['password']}")


def is_guru():
    return session.get("role") == "guru"


def role_required(role):
    """Batasi halaman hanya untuk 'guru' atau hanya untuk 'siswa'."""
    def deco(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Silakan login terlebih dahulu.", "warning")
                return redirect(url_for("login"))
            if session.get("role") != role:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return deco


def scope():
    """Guru melihat kegiatan semua siswa; siswa hanya miliknya sendiri."""
    if is_guru():
        return "u.role = 'siswa'", []
    return "k.user_id = %s", [session["user_id"]]


# ------------------------------------------------------------------
# Keamanan: login wajib + CSRF
# ------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Silakan login terlebih dahulu.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def csrf_protect():
    if request.method == "POST":
        token = session.get("csrf_token")
        if not token or token != request.form.get("csrf_token"):
            abort(400, "Token keamanan (CSRF) tidak valid. Muat ulang halaman lalu coba lagi.")


@app.context_processor
def inject_globals():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return {
        "csrf_token": session["csrf_token"],
        "nama_user": session.get("nama_lengkap", ""),
        "role": session.get("role", ""),
        "STATUS_LIST": STATUS_LIST,
    }


@app.after_request
def no_cache(resp):
    # Agar tombol "Back" setelah logout tidak menampilkan halaman lama
    if "user_id" in session:
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.template_filter("tgl")
def format_tanggal(value):
    if not value:
        return ""
    if isinstance(value, str):
        value = datetime.strptime(value, "%Y-%m-%d").date()
    return f"{value.day} {NAMA_BULAN[value.month]} {value.year}"


# ------------------------------------------------------------------
# Validasi
# ------------------------------------------------------------------
def validate_kegiatan(form):
    data = {
        "tanggal": form.get("tanggal", "").strip(),
        "nama_kegiatan": form.get("nama_kegiatan", "").strip(),
        "deskripsi": form.get("deskripsi", "").strip(),
        "waktu_mulai": form.get("waktu_mulai", "").strip(),
        "waktu_selesai": form.get("waktu_selesai", "").strip(),
        "status": form.get("status", "").strip(),
    }
    errors = []
    try:
        datetime.strptime(data["tanggal"], "%Y-%m-%d")
    except ValueError:
        errors.append("Tanggal tidak valid.")
    if not data["nama_kegiatan"]:
        errors.append("Nama kegiatan wajib diisi.")
    elif len(data["nama_kegiatan"]) > 150:
        errors.append("Nama kegiatan maksimal 150 karakter.")
    if len(data["deskripsi"]) > 2000:
        errors.append("Deskripsi maksimal 2000 karakter.")
    try:
        t1 = datetime.strptime(data["waktu_mulai"], "%H:%M")
        t2 = datetime.strptime(data["waktu_selesai"], "%H:%M")
        if t2 <= t1:
            errors.append("Waktu selesai harus setelah waktu mulai.")
    except ValueError:
        errors.append("Waktu mulai/selesai tidak valid.")
    if data["status"] not in STATUS_LIST:
        errors.append("Status harus Selesai atau Berlangsung.")
    return data, errors


def parse_date(text):
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


# ------------------------------------------------------------------
# Autentikasi
# ------------------------------------------------------------------
@app.route("/")
def index():
    return redirect(url_for("dashboard" if "user_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Username dan password wajib diisi.", "danger")
        else:
            user = query("SELECT * FROM users WHERE username = %s", (username,), one=True)
            if user and check_password_hash(user["password_hash"], password):
                session.clear()
                session["user_id"] = user["id"]
                session["nama_lengkap"] = user["nama_lengkap"]
                session["role"] = user["role"]
                session["csrf_token"] = secrets.token_hex(16)
                return redirect(url_for("dashboard"))
            flash("Username atau password salah.", "danger")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Anda telah logout.", "success")
    return redirect(url_for("login"))


# ------------------------------------------------------------------
# Dashboard
# ------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    sc, sp = scope()
    stat = query(
        f"""SELECT COUNT(*) AS total,
                  COALESCE(SUM(k.tanggal = CURDATE()), 0) AS hari_ini,
                  COALESCE(SUM(k.status = 'Selesai'), 0) AS selesai,
                  COALESCE(SUM(k.status = 'Berlangsung'), 0) AS berlangsung
           FROM kegiatan k JOIN users u ON u.id = k.user_id WHERE {sc}""", sp, one=True)
    jumlah_siswa = None
    if is_guru():
        jumlah_siswa = query("SELECT COUNT(*) AS n FROM users WHERE role = 'siswa'", one=True)["n"]

    # Data grafik: jumlah kegiatan 7 hari terakhir
    start = date.today() - timedelta(days=6)
    rows = query(
        f"""SELECT k.tanggal, COUNT(*) AS n FROM kegiatan k JOIN users u ON u.id = k.user_id
            WHERE {sc} AND k.tanggal >= %s GROUP BY k.tanggal""", sp + [start])
    counts = {r["tanggal"]: r["n"] for r in rows}
    labels, values = [], []
    for i in range(7):
        d = start + timedelta(days=i)
        labels.append(f"{d.day} {NAMA_BULAN[d.month][:3]}")
        values.append(int(counts.get(d, 0)))

    terbaru = query(
        f"""SELECT k.*, u.nama_lengkap AS siswa FROM kegiatan k JOIN users u ON u.id = k.user_id
            WHERE {sc} ORDER BY k.tanggal DESC, k.waktu_mulai DESC LIMIT 5""", sp)
    return render_template("dashboard.html", stat=stat, labels=labels, values=values,
                           terbaru=terbaru, jumlah_siswa=jumlah_siswa, halaman="dashboard")


# ------------------------------------------------------------------
# Data kegiatan (CRUD)
# ------------------------------------------------------------------
@app.route("/kegiatan")
@login_required
def kegiatan():
    q = request.args.get("q", "").strip()
    tanggal = request.args.get("tanggal", "").strip()
    status = request.args.get("status", "").strip()
    siswa_id = request.args.get("siswa", type=int) if is_guru() else None
    page = max(request.args.get("page", 1, type=int) or 1, 1)

    sc, sp = scope()
    where, params = [sc], list(sp)
    if q:
        where.append("(k.nama_kegiatan LIKE %s OR k.deskripsi LIKE %s)")
        params += [f"%{q}%", f"%{q}%"]
    if parse_date(tanggal):
        where.append("k.tanggal = %s")
        params.append(tanggal)
    if status in STATUS_LIST:
        where.append("k.status = %s")
        params.append(status)
    if siswa_id:
        where.append("k.user_id = %s")
        params.append(siswa_id)
    where_sql = " AND ".join(where)
    base = "FROM kegiatan k JOIN users u ON u.id = k.user_id"

    total = query(f"SELECT COUNT(*) AS n {base} WHERE {where_sql}", params, one=True)["n"]
    pages = max((total + config.PER_PAGE - 1) // config.PER_PAGE, 1)
    page = min(page, pages)
    offset = (page - 1) * config.PER_PAGE
    rows = query(
        f"""SELECT k.*, u.nama_lengkap AS siswa {base} WHERE {where_sql}
            ORDER BY k.tanggal DESC, k.waktu_mulai DESC LIMIT %s OFFSET %s""",
        params + [config.PER_PAGE, offset])

    daftar_siswa = daftar_siswa_list() if is_guru() else []
    filters = {k: v for k, v in (("q", q), ("tanggal", tanggal), ("status", status), ("siswa", siswa_id)) if v}
    return render_template("kegiatan.html", rows=rows, total=total, page=page, pages=pages,
                           offset=offset, filters=filters, q=q, tanggal=tanggal, status=status,
                           siswa_id=siswa_id, daftar_siswa=daftar_siswa, halaman="kegiatan")


def daftar_siswa_list():
    return query("SELECT id, nama_lengkap, kelas FROM users WHERE role = 'siswa' ORDER BY nama_lengkap")


@app.route("/kegiatan/tambah", methods=["GET", "POST"])
@role_required("siswa")
def tambah_kegiatan():
    data = {"tanggal": date.today().isoformat(), "nama_kegiatan": "", "deskripsi": "",
            "waktu_mulai": "08:00", "waktu_selesai": "16:00", "status": "Berlangsung"}
    if request.method == "POST":
        data, errors = validate_kegiatan(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            execute(
                """INSERT INTO kegiatan (user_id, tanggal, nama_kegiatan, deskripsi, waktu_mulai, waktu_selesai, status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (session["user_id"], data["tanggal"], data["nama_kegiatan"], data["deskripsi"],
                 data["waktu_mulai"], data["waktu_selesai"], data["status"]))
            flash("Kegiatan berhasil disimpan.", "success")
            return redirect(url_for("kegiatan"))
    return render_template("tambah_kegiatan.html", data=data, halaman="tambah")


def get_own_kegiatan(kid):
    """Ambil kegiatan milik user yang sedang login saja (pembatasan akses)."""
    row = query("SELECT * FROM kegiatan WHERE id = %s AND user_id = %s",
                (kid, session["user_id"]), one=True)
    if not row:
        abort(404)
    return row


@app.route("/kegiatan/edit/<int:kid>", methods=["GET", "POST"])
@role_required("siswa")
def edit_kegiatan(kid):
    row = get_own_kegiatan(kid)
    data = dict(row)
    data["tanggal"] = row["tanggal"].isoformat()
    if request.method == "POST":
        data, errors = validate_kegiatan(request.form)
        if errors:
            for e in errors:
                flash(e, "danger")
        else:
            execute(
                """UPDATE kegiatan SET tanggal=%s, nama_kegiatan=%s, deskripsi=%s,
                          waktu_mulai=%s, waktu_selesai=%s, status=%s
                   WHERE id=%s AND user_id=%s""",
                (data["tanggal"], data["nama_kegiatan"], data["deskripsi"], data["waktu_mulai"],
                 data["waktu_selesai"], data["status"], kid, session["user_id"]))
            flash("Kegiatan berhasil diperbarui.", "success")
            return redirect(url_for("kegiatan"))
    return render_template("edit_kegiatan.html", data=data, kid=kid, halaman="kegiatan")


@app.route("/kegiatan/hapus/<int:kid>", methods=["POST"])
@role_required("siswa")
def hapus_kegiatan(kid):
    get_own_kegiatan(kid)
    execute("DELETE FROM kegiatan WHERE id = %s AND user_id = %s", (kid, session["user_id"]))
    flash("Kegiatan berhasil dihapus.", "success")
    return redirect(request.referrer or url_for("kegiatan"))


# ------------------------------------------------------------------
# Laporan
# ------------------------------------------------------------------
def laporan_data():
    """Ambil data laporan sesuai filter di URL (dipakai halaman & PDF)."""
    tgl_awal = request.args.get("tgl_awal", "").strip()
    tgl_akhir = request.args.get("tgl_akhir", "").strip()
    bulan = request.args.get("bulan", "").strip()  # format YYYY-MM
    siswa_id = request.args.get("siswa", type=int) if is_guru() else None

    sc, sp = scope()
    where, params = [sc], list(sp)
    if siswa_id:
        where.append("k.user_id = %s")
        params.append(siswa_id)
    periode = "Semua periode"
    bulan_ok = None
    if bulan:
        try:
            bulan_ok = datetime.strptime(bulan, "%Y-%m")
        except ValueError:
            bulan_ok = None
    if bulan_ok:
        where.append("YEAR(k.tanggal) = %s AND MONTH(k.tanggal) = %s")
        params += [bulan_ok.year, bulan_ok.month]
        periode = f"{NAMA_BULAN[bulan_ok.month]} {bulan_ok.year}"
    else:
        a, b = parse_date(tgl_awal), parse_date(tgl_akhir)
        if a:
            where.append("k.tanggal >= %s")
            params.append(a)
        if b:
            where.append("k.tanggal <= %s")
            params.append(b)
        if a and b:
            periode = f"{format_tanggal(a)} s/d {format_tanggal(b)}"
        elif a:
            periode = f"Mulai {format_tanggal(a)}"
        elif b:
            periode = f"Sampai {format_tanggal(b)}"

    rows = query(
        f"""SELECT k.*, u.nama_lengkap AS siswa FROM kegiatan k JOIN users u ON u.id = k.user_id
            WHERE {' AND '.join(where)} ORDER BY u.nama_lengkap ASC, k.tanggal ASC, k.waktu_mulai ASC""", params)
    ringkas = {
        "total": len(rows),
        "selesai": sum(1 for r in rows if r["status"] == "Selesai"),
        "berlangsung": sum(1 for r in rows if r["status"] == "Berlangsung"),
    }
    filters = {k: v for k, v in (("tgl_awal", tgl_awal), ("tgl_akhir", tgl_akhir),
                                 ("bulan", bulan), ("siswa", siswa_id)) if v}
    return rows, ringkas, periode, filters


def laporan_identitas():
    """Identitas di kepala laporan: siswa terpilih / semua siswa (guru) / diri sendiri (siswa)."""
    if is_guru():
        sid = request.args.get("siswa", type=int)
        if sid:
            u = query("SELECT * FROM users WHERE id = %s AND role = 'siswa'", (sid,), one=True)
            if u:
                return u
        guru = query("SELECT * FROM users WHERE id = %s", (session["user_id"],), one=True)
        return {"nama_lengkap": "Semua siswa", "kelas": "-", "jurusan": "-", "sekolah": guru["sekolah"]}
    return query("SELECT * FROM users WHERE id = %s", (session["user_id"],), one=True)


@app.route("/laporan")
@login_required
def laporan():
    rows, ringkas, periode, filters = laporan_data()
    user = laporan_identitas()
    return render_template("laporan.html", rows=rows, ringkas=ringkas, periode=periode,
                           filters=filters, user=user, halaman="laporan",
                           daftar_siswa=daftar_siswa_list() if is_guru() else [],
                           siswa_id=filters.get("siswa"), hari_ini=date.today())


@app.route("/laporan/pdf")
@login_required
def laporan_pdf():
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape

    rows, ringkas, periode, _ = laporan_data()
    user = laporan_identitas()
    tampil_siswa = is_guru()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            title="Laporan Kegiatan PKL")
    styles = getSampleStyleSheet()
    pink = colors.HexColor("#c97b93")
    title = ParagraphStyle("t", parent=styles["Title"], textColor=pink, fontSize=18)
    normal = ParagraphStyle("n", parent=styles["Normal"], fontSize=9.5, leading=13)
    cell = ParagraphStyle("c", parent=styles["Normal"], fontSize=8.5, leading=11)

    el = [Paragraph("LAPORAN KEGIATAN SELAMA PKL", title), Spacer(1, 6)]
    for label, val in (("Nama", user["nama_lengkap"]),
                       ("Kelas / Jurusan", f"{user['kelas']} / {user['jurusan']}"),
                       ("Sekolah", user["sekolah"]), ("Periode", periode)):
        el.append(Paragraph(f"<b>{label}</b>: {escape(val or '-')}", normal))
    el.append(Paragraph(f"<b>Jumlah kegiatan</b>: {ringkas['total']} "
                        f"(Selesai: {ringkas['selesai']}, Berlangsung: {ringkas['berlangsung']})", normal))
    el.append(Spacer(1, 10))

    head = ["No", "Tanggal"] + (["Siswa"] if tampil_siswa else []) + ["Nama Kegiatan", "Deskripsi", "Waktu", "Status"]
    data = [head]
    for i, r in enumerate(rows, 1):
        data.append([str(i), format_tanggal(r["tanggal"])]
                    + ([Paragraph(escape(r["siswa"]), cell)] if tampil_siswa else [])
                    + [Paragraph(escape(r["nama_kegiatan"]), cell),
                       Paragraph(escape(r["deskripsi"] or "-"), cell),
                       f"{r['waktu_mulai']} - {r['waktu_selesai']}", r["status"]])
    if not rows:
        data.append([""] * (len(head) - 4) + ["Tidak ada data", "", "", ""])
    widths = ([1.0, 3.0, 3.6, 5.0, 8.0, 3.0, 2.4] if tampil_siswa else [1.0, 3.2, 6.0, 10.0, 3.2, 2.6])
    table = Table(data, repeatRows=1, colWidths=[w * cm for w in widths])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), pink), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e5c9d3")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fdf3f6")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    el.append(table)
    el.append(Spacer(1, 12))
    el.append(Paragraph(f"Dicetak pada {format_tanggal(date.today())}", normal))
    doc.build(el)
    buf.seek(0)
    return send_file(buf, mimetype="application/pdf", as_attachment=True,
                     download_name=f"laporan_pkl_{date.today().isoformat()}.pdf")


# ------------------------------------------------------------------
# Profil
# ------------------------------------------------------------------
@app.route("/profil")
@login_required
def profil():
    user = query("SELECT * FROM users WHERE id = %s", (session["user_id"],), one=True)
    return render_template("profil.html", user=user, halaman="profil")


@app.route("/profil/edit", methods=["POST"])
@login_required
def profil_edit():
    f = request.form
    nama = f.get("nama_lengkap", "").strip()
    username = f.get("username", "").strip()
    kelas, jurusan, sekolah = (f.get(k, "").strip() for k in ("kelas", "jurusan", "sekolah"))
    if is_guru():  # guru tidak punya kelas/jurusan
        kelas = jurusan = ""
    errors = []
    if not nama or len(nama) > 100:
        errors.append("Nama lengkap wajib diisi (maks. 100 karakter).")
    if not username or len(username) < 3 or len(username) > 50 or not username.replace("_", "").replace(".", "").isalnum():
        errors.append("Username 3-50 karakter, hanya huruf, angka, titik, atau underscore.")
    if len(kelas) > 30 or len(jurusan) > 100 or len(sekolah) > 150:
        errors.append("Kelas/jurusan/sekolah terlalu panjang.")
    if not errors:
        dup = query("SELECT id FROM users WHERE username = %s AND id <> %s", (username, session["user_id"]), one=True)
        if dup:
            errors.append("Username sudah dipakai pengguna lain.")
    if errors:
        for e in errors:
            flash(e, "danger")
    else:
        execute("UPDATE users SET nama_lengkap=%s, username=%s, kelas=%s, jurusan=%s, sekolah=%s WHERE id=%s",
                (nama, username, kelas, jurusan, sekolah, session["user_id"]))
        session["nama_lengkap"] = nama
        flash("Profil berhasil diperbarui.", "success")
    return redirect(url_for("profil"))


@app.route("/profil/password", methods=["POST"])
@login_required
def profil_password():
    lama = request.form.get("password_lama", "")
    baru = request.form.get("password_baru", "")
    ulang = request.form.get("password_ulang", "")
    user = query("SELECT * FROM users WHERE id = %s", (session["user_id"],), one=True)
    if not check_password_hash(user["password_hash"], lama):
        flash("Password lama salah.", "danger")
    elif len(baru) < 6:
        flash("Password baru minimal 6 karakter.", "danger")
    elif baru != ulang:
        flash("Konfirmasi password tidak cocok.", "danger")
    else:
        execute("UPDATE users SET password_hash=%s WHERE id=%s",
                (generate_password_hash(baru), session["user_id"]))
        flash("Password berhasil diganti.", "success")
    return redirect(url_for("profil"))


# ------------------------------------------------------------------
# Kelola akun siswa (khusus guru)
# ------------------------------------------------------------------
@app.route("/siswa")
@role_required("guru")
def data_siswa():
    rows = query(
        """SELECT u.*, COUNT(k.id) AS jml_kegiatan FROM users u
           LEFT JOIN kegiatan k ON k.user_id = u.id
           WHERE u.role = 'siswa' GROUP BY u.id ORDER BY u.nama_lengkap""")
    return render_template("siswa.html", rows=rows, halaman="siswa")


@app.route("/siswa/tambah", methods=["POST"])
@role_required("guru")
def tambah_siswa():
    f = request.form
    nama = f.get("nama_lengkap", "").strip()
    username = f.get("username", "").strip()
    password = f.get("password", "")
    kelas, jurusan, sekolah = (f.get(k, "").strip() for k in ("kelas", "jurusan", "sekolah"))
    errors = []
    if not nama or len(nama) > 100:
        errors.append("Nama lengkap wajib diisi (maks. 100 karakter).")
    if not username or len(username) < 3 or len(username) > 50 or not username.replace("_", "").replace(".", "").isalnum():
        errors.append("Username 3-50 karakter, hanya huruf, angka, titik, atau underscore.")
    if len(password) < 6:
        errors.append("Password minimal 6 karakter.")
    if len(kelas) > 30 or len(jurusan) > 100 or len(sekolah) > 150:
        errors.append("Kelas/jurusan/sekolah terlalu panjang.")
    if not errors and query("SELECT id FROM users WHERE username = %s", (username,), one=True):
        errors.append("Username sudah dipakai.")
    if errors:
        for e in errors:
            flash(e, "danger")
    else:
        execute("INSERT INTO users (nama_lengkap, username, password_hash, role, kelas, jurusan, sekolah)"
                " VALUES (%s, %s, %s, 'siswa', %s, %s, %s)",
                (nama, username, generate_password_hash(password), kelas, jurusan, sekolah))
        flash(f"Akun siswa '{nama}' berhasil dibuat.", "success")
    return redirect(url_for("data_siswa"))


@app.route("/siswa/reset/<int:sid>", methods=["POST"])
@role_required("guru")
def reset_password_siswa(sid):
    baru = request.form.get("password_baru", "")
    siswa = query("SELECT id, nama_lengkap FROM users WHERE id = %s AND role = 'siswa'", (sid,), one=True)
    if not siswa:
        abort(404)
    if len(baru) < 6:
        flash("Password baru minimal 6 karakter.", "danger")
    else:
        execute("UPDATE users SET password_hash = %s WHERE id = %s AND role = 'siswa'",
                (generate_password_hash(baru), sid))
        flash(f"Password {siswa['nama_lengkap']} berhasil direset.", "success")
    return redirect(url_for("data_siswa"))


@app.route("/siswa/hapus/<int:sid>", methods=["POST"])
@role_required("guru")
def hapus_siswa(sid):
    siswa = query("SELECT id, nama_lengkap FROM users WHERE id = %s AND role = 'siswa'", (sid,), one=True)
    if not siswa:
        abort(404)
    execute("DELETE FROM users WHERE id = %s AND role = 'siswa'", (sid,))  # kegiatan ikut terhapus (CASCADE)
    flash(f"Akun {siswa['nama_lengkap']} beserta kegiatannya dihapus.", "success")
    return redirect(url_for("data_siswa"))


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", kode=403, pesan="Anda tidak memiliki akses ke halaman ini."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", kode=404, pesan="Halaman atau data tidak ditemukan."), 404


@app.errorhandler(400)
def bad_request(e):
    return render_template("error.html", kode=400, pesan=getattr(e, "description", "Permintaan tidak valid.")), 400


if __name__ == "__main__":
    try:
        ensure_default_users()
    except mysql.connector.Error as err:
        print("\n[ERROR] Tidak bisa terhubung ke database MySQL:", err)
        print("Periksa: (1) MySQL sudah menyala, (2) database.sql sudah diimpor, (3) isi config.py benar.\n")
        raise SystemExit(1)
    app.run(debug=True)
