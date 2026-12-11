# Playback Sequencer (Web)

Aplikasi playback multitrack untuk band/worship: masukkan 1 MP3, instrumen dipisah otomatis
menjadi **Drum, Bass, Gitar, Keyboard, Vocal** (+ Lainnya), lengkap dengan **click tempo** dan **voice guide**.

## Isi folder
- `index.html`: aplikasi web (mixer, transport, section, click, voice guide, setlist)
- `server.py`: server lokal yang menjalankan AI pemisah instrumen (Demucs `htdemucs_6s`)
- `start-windows.bat` / `start-mac-linux.sh`: sekali klik untuk install & jalan
- `requirements.txt`

## Cara menjalankan
1. Install **Python 3.10 atau 3.11** (centang "Add to PATH" di Windows).
2. Install **FFmpeg** dan pastikan ada di PATH (Windows: `winget install ffmpeg`, Mac: `brew install ffmpeg`).
3. Klik dua kali `start-windows.bat` (Windows) atau jalankan `./start-mac-linux.sh`.
   Pertama kali akan mengunduh library (PyTorch ±2 GB) dan model AI, jadi butuh waktu.
4. Browser terbuka di **http://localhost:8000** (pakai Chrome/Edge).

GPU NVIDIA (opsional, jauh lebih cepat): sebelum langkah 3, aktifkan `.venv` lalu install PyTorch versi CUDA dari pytorch.org
(versi yang cocok dengan demucs 4.0.1: torch 2.0.x, torchaudio 2.0.x).

## Cara pakai
1. **Import MP3 (auto split)** atau tarik file ke layar. Tunggu progres split selesai.
   Sudah punya stem? Pakai **Import stems** (nama file berisi drum/bass/guitar/keys/vocal akan dikenali otomatis).
2. Cek **BPM**: otomatis terdeteksi dari stem drum. Kalau click meleset, buka tab **Tempo & Click** dan geser beat 1, atau pakai **Tap**.
3. Tandai **section**: putar lagu, pilih nama (Intro, Verse 1, Chorus, Reff, Bridge, ...), tekan **M** di awal tiap bagian.
   Voice guide akan menyebut nama section 1 bar sebelumnya (bisa diubah ke 2 ketukan / 2 bar).
4. **Voice Guide**: secara default suara otomatis browser (TTS). Supaya presisi dan bisa masuk jalur in-ear,
   rekam suaramu sendiri per kata di tab Voice Guide (atau impor file suara).
5. **Output**: mode *Split* = click + guide di kiri (in-ear), musik di kanan (FOH). Tombol **IE** mengirim track mana pun ke jalur in-ear.
   Pilih audio interface di "Perangkat output".
6. **Simpan ke setlist**: lagu + stem + section tersimpan di browser, tidak perlu split ulang.

## Shortcut
Spasi = play/pause · Enter = ke awal · M = tambah section · L = loop section · 1–9 = lompat ke section
· ←/→ = mundur/maju 1 bar · C = mute click · N/P = lagu berikutnya/sebelumnya di setlist

## Catatan
- Kualitas pemisahan: drum, bass, dan vokal biasanya bersih; gitar dan keyboard (piano) lebih sulit,
  dan synth/pad sering masuk ke track **Lainnya**. Track **Original (mix)** ikut dimuat dalam keadaan mute untuk perbandingan.
- Waktu proses di CPU: beberapa menit per lagu. Satu lagu diproses dalam satu waktu.
- Semua berjalan di komputermu sendiri; tidak ada file yang dikirim ke internet.
