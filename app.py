
import os
from datetime import datetime, date
import io
import pytz
from flask import Flask, render_template, request, redirect, url_for, jsonify, send_file, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, func
import qrcode

# Twilio for WhatsApp notifications (optional, configure via env vars)
try:
    from twilio.rest import Client as TwilioClient
    TWILIO_AVAILABLE = True
except Exception:
    TWILIO_AVAILABLE = False

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "absensi.db")

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{DB_PATH}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.environ.get('FLASK_SECRET', 'change-me')

db = SQLAlchemy(app)

class Siswa(db.Model):
    __tablename__ = "Siswa"
    ID_Siswa = db.Column(db.String(32), primary_key=True)
    Nama_Siswa = db.Column(db.String(120), nullable=False)
    Kelas = db.Column(db.String(20), nullable=False)
    QR_Code = db.Column(db.String(255), nullable=True)
    Phone = db.Column(db.String(32), nullable=True)  # E.164 phone number for WhatsApp (e.g. +62812...)

    def qr_payload(self):
        return self.QR_Code or f"SID:{self.ID_Siswa}"

class Absensi(db.Model):
    __tablename__ = "Absensi"
    ID_Absensi = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ID_Siswa = db.Column(db.String(32), db.ForeignKey("Siswa.ID_Siswa"), nullable=False, index=True)
    Tanggal = db.Column(db.Date, nullable=False, index=True)
    Jam = db.Column(db.String(12), nullable=False)  # store time as text HH:MM:SS
    Status = db.Column(db.String(12), nullable=False, default="Hadir")
    siswa = db.relationship("Siswa", backref=db.backref("absensi", lazy=True))
    __table_args__ = (CheckConstraint("Status in ('Hadir','Tidak Hadir')", name="ck_status_values"),)

def now_jakarta():
    tz = pytz.timezone("Asia/Jakarta")
    now = datetime.now(tz)
    return now.date(), now.strftime("%H:%M:%S")

def ensure_db():
    if not os.path.exists(DB_PATH):
        with app.app_context():
            db.create_all()

def send_whatsapp_via_twilio(to_e164, message):
    # requires env vars TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM (e.g. 'whatsapp:+1415...')
    if not TWILIO_AVAILABLE:
        app.logger.warning("Twilio library not installed; cannot send WhatsApp.")
        return False, "twilio_not_installed"
    sid = os.environ.get("TWILIO_ACCOUNT_SID")
    token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_ = os.environ.get("TWILIO_WHATSAPP_FROM")  # must be like 'whatsapp:+1415...'
    if not (sid and token and from_):
        app.logger.warning("Twilio env vars missing; skipping WhatsApp send.")
        return False, "twilio_not_configured"
    try:
        client = TwilioClient(sid, token)
        msg = client.messages.create(body=message, from_=from_, to=f"whatsapp:{to_e164}")
        return True, msg.sid
    except Exception as e:
        app.logger.exception("Twilio send failed")
        return False, str(e)

@app.route('/')
def home():
    total_siswa = db.session.scalar(db.select(func.count()).select_from(Siswa)) or 0
    total_hadir_today = db.session.scalar(
        db.select(func.count()).select_from(Absensi).where(
            Absensi.Tanggal == date.today(), Absensi.Status == "Hadir"
        )
    ) or 0
    return render_template('home.html', total_siswa=total_siswa, total_hadir_today=total_hadir_today)

@app.route('/siswa', methods=['GET','POST'])
def siswa():
    if request.method == 'POST':
        id_siswa = (request.form.get('ID_Siswa') or '').strip()
        nama = (request.form.get('Nama_Siswa') or '').strip()
        kelas = (request.form.get('Kelas') or '').strip()
        qr_code = (request.form.get('QR_Code') or '').strip()
        phone = (request.form.get('Phone') or '').strip()

        if not id_siswa or not nama or not kelas:
            flash('Isi ID, Nama, dan Kelas.', 'error')
            return redirect(url_for('siswa'))

        if db.session.get(Siswa, id_siswa):
            flash('ID sudah ada.', 'error')
            return redirect(url_for('siswa'))

        s = Siswa(ID_Siswa=id_siswa, Nama_Siswa=nama, Kelas=kelas, QR_Code=qr_code or None, Phone=phone or None)
        db.session.add(s)
        db.session.commit()
        flash('Siswa ditambahkan.', 'success')
        return redirect(url_for('siswa'))

    siswa = db.session.execute(db.select(Siswa).order_by(Siswa.Kelas, Siswa.Nama_Siswa)).scalars().all()
    return render_template('siswa.html', siswa=siswa)

@app.route('/siswa/<id_siswa>/kartu')
def kartu(id_siswa):
    s = db.session.get(Siswa, id_siswa)
    if not s:
        return "Siswa tidak ditemukan", 404
    return render_template('kartu.html', s=s)

@app.route('/qr/<id_siswa>.png')
def qr_image(id_siswa):
    s = db.session.get(Siswa, id_siswa)
    if not s:
        return "Siswa tidak ditemukan", 404
    img = qrcode.make(s.qr_payload())
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return send_file(buf, mimetype='image/png')

@app.route('/scan')
def scan():
    return render_template('scan.html')

@app.route('/api/absen', methods=['POST'])
def api_absen():
    data = request.get_json(silent=True) or {}
    payload = (data.get('payload') or '').strip()
    status = (data.get('status') or 'Hadir').strip()
    if status not in ('Hadir','Tidak Hadir'):
        return jsonify({'ok':False,'error':'Status invalid'}),400

    id_siswa = payload.split('SID:',1)[1].strip() if payload.startswith('SID:') else payload
    s = db.session.get(Siswa, id_siswa)
    if not s:
        return jsonify({'ok':False,'error':'Siswa tidak ditemukan'}),404

    today, jam = now_jakarta()
    existing = db.session.execute(db.select(Absensi).where(Absensi.ID_Siswa==s.ID_Siswa, Absensi.Tanggal==today)).scalar_one_or_none()
    if existing:
        existing.Status = status
        existing.Jam = jam
    else:
        a = Absensi(ID_Siswa=s.ID_Siswa, Tanggal=today, Jam=jam, Status=status)
        db.session.add(a)
    db.session.commit()

    # Send WhatsApp notification if phone exists and Twilio configured
    sent = None
    if s.Phone:
        msg = f"Halo {s.Nama_Siswa}, absensi hari ini tercatat: {status} pada jam {jam}."
        ok, info = send_whatsapp_via_twilio(s.Phone, msg)
        sent = {'ok':ok, 'info':info}

    return jsonify({'ok':True,'message':f'Absensi {s.Nama_Siswa} tercatat: {status}', 'whatsapp':sent})

@app.route('/absensi')
def absensi_list():
    q_date = request.args.get('tanggal')
    if q_date:
        try:
            target = datetime.strptime(q_date, '%Y-%m-%d').date()
        except Exception:
            target = date.today()
    else:
        target = date.today()
    records = db.session.execute(db.select(Absensi).where(Absensi.Tanggal==target).order_by(Absensi.ID_Siswa)).scalars().all()
    siswa_map = {s.ID_Siswa: s for s in db.session.execute(db.select(Siswa)).scalars().all()}
    return render_template('absensi.html', records=records, target_date=target, siswa_map=siswa_map)

if __name__ == '__main__':
    ensure_db()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)), debug=False)
