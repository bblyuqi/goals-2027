# 🍓🍵 My 2027 Goals

## Cara online-kan (jadi link)
1. Buat akun di github.com, lalu buat repository baru (boleh Private).
2. Klik "uploading an existing file", drag semua isi folder ini, lalu Commit.
3. Buka share.streamlit.io, login pakai GitHub, klik "Create app".
4. Pilih repository kamu, Main file path: `app.py`, lalu Deploy.
5. Supaya cuma kamu yang bisa buka: di Settings > Secrets, isi
   `password = "ganti-dengan-passwordmu"`

## Tema warna
Folder `.streamlit` (berisi `config.toml`) sering tersembunyi di komputer. Kalau tidak ikut
ter-upload, di GitHub klik "Add file > Create new file", beri nama `.streamlit/config.toml`,
lalu tempel isi file tersebut.

## Data
Data tersimpan di `data.json` pada server. Di Streamlit Cloud file ini bisa hilang saat
restart/update, jadi rutin Download backup dari menu Backup.

## Jalankan di laptop (opsional)
    pip install -r requirements.txt
    streamlit run app.py
