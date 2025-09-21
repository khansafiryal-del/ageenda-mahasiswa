from flask import Flask, render_template, request, redirect, url_for
import json, os
from datetime import datetime

app = Flask(__name__)

# ---------- FILTER JINJA ---------- 
@app.template_filter('datetimeformat')
def datetimeformat(value):
    try:
        dt = datetime.strptime(value, "%Y-%m-%dT%H:%M")
        return dt.strftime("%H:%M %d-%m-%Y")
    except ValueError:
        try:
            dt = datetime.strptime(value, "%Y-%m-%d")
            return dt.strftime("%H:%M %d-%m-%Y")
        except:
            return value
    except:
        return value

# ---------- FUNGSI UTILITAS ----------
JADWAL_FILE = "data/jadwal.json"
TUGAS_FILE = "data/tugas.json"

def load_data(file):
    if not os.path.exists(file):
        return []
    with open(file, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(file, data):
    os.makedirs(os.path.dirname(file), exist_ok=True)
    with open(file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def hitung_total_sks(jadwal):
    total = 0
    for item in jadwal:
        try:
            total += int(item.get("sks", 0))
        except:
            continue
    return total

def tugas_mendekati_deadline(tugas):
    soon = []
    now = datetime.now()
    for t in tugas:
        try:
            dl_str = t.get("deadline","")
            if 'T' in dl_str:
                dl = datetime.strptime(dl_str, "%Y-%m-%dT%H:%M")
            else:
                dl = datetime.strptime(dl_str, "%Y-%m-%d")

            if (dl - now).days <= 2 and (dl > now) and not t.get("status", False):
                soon.append(t)
        except:
            continue
    return soon

# ---------- ROUTE DASHBOARD ----------
@app.route("/")
def dashboard():
    jadwal = load_data(JADWAL_FILE)
    tugas = load_data(TUGAS_FILE)

    hari_ini = datetime.now().strftime("%A")
    jadwal_hari_ini = [j for j in jadwal if j.get("hari","").lower() == hari_ini.lower()]
    tugas_belum = [t for t in tugas if not t.get("status", False)]
    total_sks_semua = hitung_total_sks(jadwal)
    total_tugas_belum = len(tugas_belum)
    tugas_segera = tugas_mendekati_deadline(tugas)

    return render_template(
        "dashboard.html",
        jadwal_hari_ini=jadwal_hari_ini,
        total_sks=total_sks_semua,
        tugas_belum=tugas_belum,
        total_tugas_belum=total_tugas_belum,
        tugas_segera=tugas_segera
    )

# ---------- ROUTE JADWAL ----------
@app.route("/jadwal", methods=["GET","POST"])
def jadwal():
    jadwal = load_data(JADWAL_FILE)
    if request.method == "POST":
        new = {
            "matkul": request.form.get("matkul","").strip(),
            "hari": request.form.get("hari","").strip().lower(),
            "jam": request.form.get("jam","").strip(),
            "ruangan": request.form.get("ruangan","").strip(),
            "dosen": request.form.get("dosen","").strip(),
            "sks": request.form.get("sks","0").strip()
        }
        jadwal.append(new)
        save_data(JADWAL_FILE, jadwal)
        return redirect(url_for("jadwal"))
    return render_template("jadwal.html", jadwal=jadwal, total_sks=hitung_total_sks(jadwal))

# ---------- ROUTE TUGAS ----------
@app.route("/tugas", methods=["GET","POST"])
def tugas():
    tugas = load_data(TUGAS_FILE)
    if request.method == "POST":
        new = {
            "nama": request.form.get("nama","").strip(),
            "matkul": request.form.get("matkul","").strip(),
            "deadline": request.form.get("deadline","").strip(),
            "status": False
        }
        tugas.append(new)
        try:
            tugas.sort(key=lambda x: datetime.strptime(x["deadline"], "%Y-%m-%d"))
        except:
            pass
        save_data(TUGAS_FILE, tugas)
        return redirect(url_for("tugas"))
    
    tugas_belum = [t for t in tugas if not t.get("status", False)]
    tugas_selesai = [t for t in tugas if t.get("status", False)]

    return render_template("tugas.html", 
                           tugas_belum=tugas_belum, 
                           tugas_selesai=tugas_selesai,
                           total_tugas=len(tugas))

@app.route("/tugas/selesai/<int:index>")
def tugas_selesai_action(index):
    tugas = load_data(TUGAS_FILE)
    if 0 <= index < len(tugas):
        tugas[index]["status"] = True
        save_data(TUGAS_FILE, tugas)
    return redirect(url_for("tugas"))

# ---------- ROUTE EDIT ----------
@app.route("/jadwal/edit/<int:index>", methods=["GET","POST"])
def edit_jadwal(index):
    jadwal = load_data(JADWAL_FILE)
    if not (0 <= index < len(jadwal)):
        return redirect(url_for("jadwal"))
    if request.method == "POST":
        jadwal[index]["matkul"] = request.form.get("matkul","").strip()
        jadwal[index]["hari"] = request.form.get("hari","").strip().lower()
        jadwal[index]["jam"] = request.form.get("jam","").strip()
        jadwal[index]["ruangan"] = request.form.get("ruangan","").strip()
        jadwal[index]["dosen"] = request.form.get("dosen","").strip()
        jadwal[index]["sks"] = request.form.get("sks","0").strip()
        save_data(JADWAL_FILE, jadwal)
        return redirect(url_for("jadwal"))
    return render_template("edit_jadwal.html", data=jadwal[index], index=index)

@app.route("/tugas/edit/<int:index>", methods=["GET","POST"])
def edit_tugas(index):
    tugas = load_data(TUGAS_FILE)
    if not (0 <= index < len(tugas)):
        return redirect(url_for("tugas"))
    if request.method == "POST":
        tugas[index]["nama"] = request.form.get("nama","").strip()
        tugas[index]["matkul"] = request.form.get("matkul","").strip()
        tugas[index]["deadline"] = request.form.get("deadline","").strip()
        save_data(TUGAS_FILE, tugas)
    return render_template("edit_tugas.html", data=tugas[index], index=index)

# ---------- ROUTE HAPUS ----------
@app.route("/hapus_jadwal/<int:index>")
def hapus_jadwal(index):
    jadwal = load_data(JADWAL_FILE)
    if 0 <= index < len(jadwal):
        jadwal.pop(index)
        save_data(JADWAL_FILE, jadwal)
    return redirect(url_for("jadwal"))

@app.route("/hapus_tugas/<int:index>")
def hapus_tugas(index):
    tugas = load_data(TUGAS_FILE)
    if 0 <= index < len(tugas):
        tugas.pop(index)
        save_data(TUGAS_FILE, tugas)
    return redirect(url_for("tugas"))

# ---------- HEALTH CHECK ----------
@app.route("/ping")
def ping():
    return {"status": "ok"}

# ---------- JALANKAN APP ----------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # Port otomatis dari environment, default 5000
    app.run(host="0.0.0.0", port=port, debug=True)
