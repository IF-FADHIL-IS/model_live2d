# ROUND 16 - 9-axis head turn + webcam QA

Status akhir: **tidak ada perubahan produksi**. Alasan teknis ada di Tahap 2-3.
Semua artefak bukti di `assets/ohto-ai/work/audit_r16/`, backup di
`assets/ohto-ai/work/backup/round16/`.

## Tahap 1 - Backup dan audit terarah

Audit implementasi `head9Axis` (banana-live2d-player 0.18.0):

- Format deformer: pohon warp/rotation bersarang, tiap deformer memiliki
  keyform grid atas `ParamAngleX x ParamAngleY` (9 pose legasi: center/left/right/
  up/down/4 diagonal -> dikonversi ke keyform), `parts` yang di-bind, `bounds`,
  `lattice` opsional, `origin` untuk rotation, dan `mirrorOf`.
- Interpolasi: linear per axis (default) atau `'extended'` (interpolasi Cubism).
- Evaluasi: keyform dibaca dari parameter mentah
  (`evalKeyformsInto(def.keyforms, p, ...)` di webglRenderer baris 4369), jadi
  offset bisa didefinisikan untuk nilai di luar clamp yaw bawaan - tetapi hanya
  jika parameter input memang mencapai nilai itu.
- `parallaxScale` mengurangi turn bawaan saat deformer aktif.
- UI sudah menampilkan toggle "9-Axis Head" dengan fallback 3-Axis yang jujur.

Backup Round 16 (tidak menimpa backup ronde lain):
`assets/ohto-ai/work/backup/round16/` berisi `pack.json`, `rig.json`, dan
`parts_sha256.txt` (41 PNG).

SHA-256 16 pertama saat backup:
| Aset | Hash |
|---|---|
| `pack.json` | `CCB60E9F3167A442` |
| `rig.json` | `51AE51214F3DA3EF` |

## Tahap 2 - Implementasi 9-axis khusus Ohto Ai

**Tidak dibuat.** Alasan berdasarkan bukti:

1. 9-axis keyform adalah rig deformer yang ditulis tangan per deformer dan per
   part: offset tiap titik grid untuk 9 arah kepala. Ini bukan nilai yang bisa
   diturunkan otomatis dari data yang ada.
2. Referensi yang tersedia hanya tampak depan (master), plus crop samping
   belakang yang sangat kecil (113x140 px di arsip Round 11). Tidak ada artwork
   profil/samping 3/4 yang mendukung rekonstruksi rahang, pipi jauh, mata jauh, dan
   potongan rambut saat 3/4. Membuat keyform tanpa referensi itu berarti
   mengarang detail profil - dilarang oleh instruksi ronde.
3. Jalur 3-axis analitik yang ada (`faceTurn.shape/place`, `headSolid`) sudah
   melakukan deformasi per fitur (bukan sekadar menggeser gambar datar), dan
   hasil QA Round 13/14 natural pada rentang yang tersedia.
4. Input ±45 tetap tidak dapat tercapai (Tahap 3), sehingga keyform untuk ±45
   tidak akan pernah dievaluasi di aplikasi saat ini.

Status: **BLOCKED** - butuh keputusan pemilik proyek dan referensi tambahan
(artwork samping/profil) sebelum implementasi 9-axis bisa dilakukan dengan jujur.

## Tahap 3 - Pengaturan head turn

Uji A/B `render.headSolid.turn` (38 default, 46, 52) dilakukan pada runtime dengan
backup dan restore otomatis:

- `pack.json` dipulihkan persis: hash `CCB60E9F3167A442` (terverifikasi).
- Hasil A/B: **tidak konklusif**. Beberapa capture kosong/terlambat akibat reload
  HMR dan instance Electron tumpang tindih (error cache disk), sehingga perbedaan
  38 vs 46 vs 52 tidak bisa dibuktikan dengan andal. Contact sheet:
  `audit_r16/ab_headsolid_turn.png` (kolom turn=38 baris atas berisi capture kosong).
- Karena tidak terbukti lebih baik, nilai tidak diubah (aturan: jangan ubah
  kecuali terbukti diperlukan).

Input ±45: **tidak tersedia** jalur aman terisolasi.
- Slider/param dibatasi ±30 oleh `PARAM_DEFINITIONS` (paket bersama).
- Sanitasi parameter aplikasi juga mengunci ±30.
- Clamp yaw ±1 di engine tetap berlaku.
- Menaikkan slider saja = zona mati; menghapus clamp / menaikkan TURN_RAD global =
  melanggar batasan.

Kebutuhan engine untuk ±45: field per-rig opsional (mis.
`faceTurn.turnLimit`/`turnScale`) plus rentang parameter per-karakter, atau
9-axis penuh dengan referensi artwork yang memadai. **Berhenti di bagian ini**
sesuai instruksi.

## Tahap 4 - QA visual runtime

Tidak ada perubahan produksi, sehingga bukti runtime Round 14 tetap valid
(`audit_r14/headyaw9_contact_sheet.png`, nilai dibaca balik: -45/-40 -> -30,
+40/+45 -> +30, sisanya tercapai). Tidak ada regresi yang mungkin karena tidak ada
file yang berubah.

## Tahap 5 - Regression webcam

- Kamera fisik tidak tersedia di lingkungan ini: uji webcam langsung
  **NOT_VERIFIED** (tidak diklaim PASS).
- Unit test tracking yang ada (`tests/cursorGaze.test.mjs`,
  `faceTrackerMirror.test.mjs`, `petFaceCompensation.test.mjs`,
  `trackingSourceState.test.mjs`) lulus pada suite terakhir (719 pass; 3 fail
  lingkungan tidak terkait tracking).
- Tidak ada perubahan kode engine/app pada ronde ini, sehingga tidak ada risiko
  regresi baru.

## Tahap 6 - Instruksi pengujian manual

Jalankan server:
```
cd C:\Users\LENOVO X13\Downloads\OHTO_AI_LIVE2D\model_live2d-upload
cmd /c "pnpm dev"
```
URL: `http://127.0.0.1:5179/?char=ohto-ai`
(Port 5179, host 127.0.0.1 dari `config/vite.config.ts:91-92`.)

Checklist manual:
1. Buka URL, pastikan karakter Ohto Ai aktif.
2. Panel Params > Head: geser Head Yaw kiri/kanan penuh (saat ini -30..+30),
   lalu kembali ke tengah. Perhatikan transisi dan hasil akhir.
3. 3/4: Head Yaw ±30 dengan Head Pitch sedikit naik/turun.
4. Gerakan cepat depan -> kiri -> kanan -> depan; perhatikan sinkronisasi rambut
   (lag/spring) dan klip hijau tidak lepas.
5. Kedipan otomatis; ekspresi Neutral/Happy/Wink; mulut: tombol vokal A I U E O
   atau audio.
6. Face Track > Start Tracking (butuh kamera + izin): uji yaw, pitch, roll,
   kedipan, mulut, gaze mata.
7. Catat: distorsi mata/hidung/mulut/rahang, gap transparan, bagian ganda,
   klip lepas.
8. Catatan: input ±45 memang belum tersedia; slider berhenti di ±30.

Tidak ada proses server atau Electron yang tertinggal setelah ronde ini.

## Tahap 7 - Ringkasan

File yang berubah: **tidak ada** file produksi.
File yang dibuat: laporan ini, folder `audit_r16/` (bukti A/B), `backup/round16/`,
`audit_r16_poses.json`.
File yang tidak berubah: 39 part, `rig.json` (`51AE5121...`), `pack.json`
(`CCB60E9F...`), `layers3`, dependency.

Validator: tidak ada perubahan produksi; kondisi pack sama seperti Round 14
(`audit-layers` PASS 0 error/4 warning baseline, build PASS, 719 pass/3 fail
lingkungan).

Keterbatasan tersisa:
- Input ±45 belum mungkin tanpa perubahan engine atau mekanisme per-karakter.
- 9-axis butuh referensi artwork samping/profil dan data keyform yang ditulis tangan.
- Uji webcam langsung belum dilakukan (tidak ada kamera).
- Tangan terpotong (Round 12) dan pivot kaus kaki (Round 13) masih terbuka.
