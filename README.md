
Hostable QR Absensi - Full package
=================================

Ini paket Flask web app siap di-host. Fitur utama:
- Data Siswa (ID, Nama, Kelas, No. WhatsApp)
- Generate QR per siswa (payload: SID:<ID>)
- Scan QR via kamera (html5-qrcode)
- Simpan absensi tanggal + jam
- Kirim notifikasi WhatsApp otomatis melalui Twilio (opsional)

=== Setup lokal (testing) ===
1. Buat folder, ekstrak project, buka terminal di folder tersebut.
2. Buat virtualenv & aktifkan:
   python -m venv .venv
   .\.venv\Scripts\activate   (Windows PowerShell) or source .venv/bin/activate (Linux/mac)
3. Install requirements:
   pip install -r requirements.txt
4. Set environment variables (opsional untuk WhatsApp):
   - TWILIO_ACCOUNT_SID
   - TWILIO_AUTH_TOKEN
   - TWILIO_WHATSAPP_FROM  (contoh: whatsapp:+14155238886)
   - FLASK_SECRET (optional, default provided)
5. Jalankan app:
   python app.py
6. Buka http://localhost:5000

=== Hosting rekomendasi ===
- Render (mudah deploy dari GitHub). See: https://render.com/docs/deploy-flask. (Render docs) 
- Railway (simple deployments). See Railway deploy guides.
- VPS / DigitalOcean with Gunicorn + Nginx. See DigitalOcean tutorial for production Flask deployment.

=== WhatsApp providers ===
- Twilio (WhatsApp via Twilio API) — reliable, sandbox for testing. Docs: https://www.twilio.com/docs/whatsapp/quickstart. (recommended) 
- 360dialog — official WhatsApp BSP for direct WhatsApp Business API access. (enterprise) 
- Fonnte — self-hosted/unofficial gateway (uses WhatsApp Web automation) — be cautious about limits and bans.

Notes:
- Twilio requires phone number onboarding for production; sandbox is available for testing.
- For production sending to many parents, use an official BSP like 360dialog / WATI / Qiscus / local provider.

If kamu mau, saya bisa:
A) Siapkan repo GitHub dengan project ini dan instruksi deploy ke Render (CI-ready).
B) Tambahkan route export XLSX untuk laporan.
C) Bantu setup Twilio sandbox & show sample env vars and test message.
D) Otomatiskan build & hosting (contoh: deploy ke Render) — tinggal beri saya akses repo atau saya buat repo for you.

References:
- Twilio WhatsApp Quickstart: https://www.twilio.com/docs/whatsapp/quickstart
- 360dialog: https://360dialog.com/whatsapp-api
- Deploy Flask on Render: https://render.com/docs/deploy-flask
- Deploy Flask with Gunicorn + Nginx (DigitalOcean): https://www.digitalocean.com/community/tutorials/how-to-serve-flask-applications-with-gunicorn-and-nginx-on-ubuntu-22-04
