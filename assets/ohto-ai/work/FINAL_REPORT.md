# Ohto Ai Live2D avatar - final report

## Goal
Full-body interactive Ohto Ai (Wonder Egg Priority) avatar on the official
`Misakago/langcore-live2d-studio` repo (Windows, local-only pipeline: no AI models,
no paid APIs), with a proper part structure, refined face/eyes, separated
body/clothing (removable clothing), and visual + technical validation.

## Inputs
- `assets/reference/ohto-ai-reference.webp` - original illustration (identity).
- `assets/reference/ohto-ai-character-design.png` - design sheet (front view = rigging
  master; large face close-up = eye textures).

## Pipeline (all local, `assets/ohto-ai/work/`)
`master2.py` -> `build_layers3.py` -> `build_eyes.py` -> `build_mouth.py` ->
`assemble_pack3.mjs` (rigkit writer), QA helpers `audit_layers.py`, `montage.py`,
`shot.cjs`, `compose_tests.py`.

## 1. Base body structure (independent of clothing)
- `body_torso` - opaque plain undersuit from the shoulders to the hips (extends under the shorts).
- `arm_base_R` / `arm_base_L` - skin arm sections from the shoulder to the wrist.
- `body_inner` - neck (skin) with overlap under the collar.
- `leg_R` / `leg_L` - skin legs extending under the socks/shoes to the ankles.
- `hand_R` / `hand_L` - complete hands (wrist, palm, thumb, fingers).
- `face_base` - the complete head shape: forehead reaches the top of the head, neck and
  hair never cut it; the hair renders above it.

## 2. Body layers (13)
body_torso, body_inner, neck_shadow, arm_base_R, arm_base_L, hand_R, hand_L, leg_R,
leg_L, sock_R, sock_L, shoe_R, shoe_L

## 3. Hair layers (4)
back_hair (behind the body), hair_side_R, hair_side_L, hair_bangs (front fringe), all
rendered above the face and independently movable.

## 4. Clothing layers (7)
jacket_torso (hoodie body, independent from the sleeves), arm_R / arm_L (hoodie
sleeves), hood, hood_strings (drawstrings + toggle), pocket, shorts

## 5. Accessory layers (2)
strap (sash) and bag (sash end at the hip) - independent of hoodie and body.

## 6. Clothing independence (toggleable)
The app supports declarative `partVisibility` in expression presets, so the pack now
ships 5 toggles in `pack.json`: `no-hoodie`, `no-shorts`, `no-bag`, `socks-only`,
`base-body` (all outer clothing hidden). Hiding a group never removes the base body.

The hoodie is reconstructed under the strap, bag and drawstrings: with `No Bag` the
sash disappears completely and the yellow hoodie remains continuous (no hole, no
strap residue). Composite proofs in `assets/ohto-ai/work/final_review/clothing/`:
`00_full.png`, `01_no_front_hair.png`, `02_no_hair.png`, `03_no_hoodie.png`,
`04_no_shorts.png`, `05_no_bag.png`, `06_base_body_only.png`, `face_no_bangs_cmp.png`.
Zoom checks: `assets/ohto-ai/work/audit/no_hair_zoom.png`, `no_bag_zoom.png`,
`full_now.png`.

## 7. Face and heterochromia
- `face_base` contains skin only: a smooth natural head oval (x 161-269, forehead to chin),
  no hair strands baked in; the full head shape stays complete when all hair is hidden.
- Hair (back, sides, front fringe) renders above the face in separate layers.
- Chin-fitted skin gradient.
- eye_R = amber (viewer left), eye_L = blue (viewer right) - never equalized;
  iris disc fitted on the pupil; closed-lid layers for blinks.
- Thin consistent line art, edge colour decontamination (no purple/blue fringes),
  no ragged edges, no masking residues.

## 8. Arm and sleeve joints
Hoodie body, both sleeves, base arms and hands are separate parts with shoulder
pivots and overlap. Arm up/down/side tests: the torso hoodie does not stretch.

## 9. Animation tests
15 general poses, 8 arm/expression poses, 10 mouth/vowel poses; expressions, blink,
wink, gaze, head and body motion all verified in the app.

## 10. Build and tests
| Check | Result |
| --- | --- |
| `node scripts/rigkit/audit-layers.mjs public/characters/ohto-ai` | PASS (0 errors, 1 warning) |
| `pnpm run check:packs` | PASS (32 standalone packs) |
| `pnpm run build` | PASS |
| `pnpm test` | 726 tests: 719 pass, 3 fail, 4 skipped |

- Warning `EYE_FRAMING_OUT_OF_RANGE` (0.087): heuristic for bust models; expected for full-body.
- 3 failing tests are environmental: 2x `tests/ciScripts.test.mjs` (CI classifier), 1x
  `auditRigDirectory ... symlink escapes` (Windows Developer Mode required).

## 11. Known limitations
- Single-illustration separation cannot invent detail hidden under other parts.
- Hands follow the arm anchor with a small offset in extreme poses (rig behaviour).
- Webcam tracking and audio lip-sync cannot be verified here (no camera/microphone).

## 12. Screenshot locations
- `assets/ohto-ai/work/final_review/poses/` - 15 poses, final face shots, `faces.png`,
  `face_final_cmp.png`, `eyes_zoom.png`, `hand_wrist.png`, `legs.png`
- `assets/ohto-ai/work/final_review/arms/` - 8 arm/expression poses + `arms.png`
- `assets/ohto-ai/work/final_review/mouth/` - 10 mouth/vowel poses + `mouths.png`
- `assets/ohto-ai/work/final_review/clothing/` - hide/show independence tests
- `assets/ohto-ai/work/audit/` and `layers3/compare.png` - layer QA comparisons

---

# Revisi 2 - finalisasi kualitas (2026-12-23)

Bagian ini adalah hasil revisi kualitas terbaru. Isi laporan sebelumnya di atas
dipertahankan sebagai riwayat.

## 1. Kondisi awal
- Paket `ohto-ai` berisi 39 bagian, kanvas 403x1183, dan lolos audit tanpa error.
- Komposit dari paket yang dikirim (bukan dari script lama) menemukan cacat nyata:
  - Saat **No Bag** aktif, tali biru masih terlihat: warna + bayangan tali
    tertanam di `jacket_torso`, `arm_L`, `body_torso`, `hood`, dan `hood_strings`.
  - Di belakang `pocket` ada lubang transparan di `jacket_torso`.
  - `sock_*` lebih sempit dari kaki, sehingga kulit dan sisa garis kaki
    (warna kaos kaki, potongan lurus) menonjol di sekitar kaos kaki.
  - `arm_base_*` dan `hand_*` membawa pinggiran kuning dari manset hoodie.
  - Rambut memiliki fringe putih sisa unmixing dan bintik lepas.
  - Saat **No Hoodie** aktif, lipatan hem hoodie ikut muncul di `shorts`
    sebagai pita zaitun.
  - Tali sisa tertanam di `hood_strings` dan ujung tali di lengan/sisi pinggul.

## 2. Bagian yang diperbaiki
- Wajah: bentuk oval dan heterokromia (kanan amber, kiri biru) dipertahankan;
  tidak ada perubahan destruktif pada `face_base`.
- Hoodie/tas: seluruh area di bawah tali direkonstruksi; bunga matahari di depan
  dipulihkan dengan mencerminkan sisi yang utuh terhadap sumbu bunga sebelum
  inpainting. Toggle **No Bag** kini benar-benar menghilangkan tali + tas.
- Tangan/lengan: pinggiran kuning dibersihkan, warna tangan diseragamkan dengan
  warna kulit wajah sambil mempertahankan bayangan dan garis jari.
- Kaos kaki/sepatu/kaki: siluet kaki dirapikan dan diwarnai ulang dengan gradasi
  kulit bersih; kaos kaki diperlebar menutup kaki; sepatu menutup pergelangan.
- Rambut: fringe putih dan komponen kecil lepas dihapus.

## 3. File yang diubah
- Baru: `assets/ohto-ai/work/refine_layers.py`, `verify_compose.py`,
  `shot_repo.cjs`, `poses_toggles.json`, `poses_toggles2.json`, `poses_toggles3.json`.
- Diubah: `assets/ohto-ai/work/assemble_pack3.mjs` (target paket bisa diatur lewat
  `OUTO_PACK_TARGET`, karena folder paket dikunci proses dev server).
- Digenerate ulang: `assets/ohto-ai/work/layers3/*.png`,
  `public/characters/ohto-ai/{rig.json,avatar.png,parts/*.png}`.
- Log: `refine.log`, `audit_after.log`, `build_baseline.log`, `build_after.log`,
  `build_final.log`, `test_baseline.log`, `test_after.log`, `test_final.log`.
- Tidak ada aset referensi, screenshot lama, dokumentasi, lisensi, atau fitur
  LangCore yang dihapus.

## 4. Perbaikan visual
- No Bag: tali dan tas hilang total di komposit statis dan di aplikasi berjalan
  (`final_review/browser_final/04_no_bag_settled.png`); hoodie kuning utuh tanpa
  lubang, tanpa bekas tali, dan bunga tetap utuh.
- Tidak ada lagi celah transparan di belakang kantong.
- Kaki/kaos kaki bersih dari garis potong dan warna kaos kaki yang tumpah.
- Base body bersih dari garis kuning hoodie dan sebagian besar sisa biru.
- Tepi rambut lebih rapi.

## 5. Hasil pengujian
| Pemeriksaan | Hasil |
| --- | --- |
| `node scripts/rigkit/audit-layers.mjs public/characters/ohto-ai` | PASS (0 error, 2 warning) |
| `pnpm run check:packs` | PASS (32 paket) |
| `node scripts/check-perf-budget.mjs` | PASS (0 error keras, 1 warning advisory untuk `seria`) |
| `node scripts/qa/check-physics.mjs` | PASS (freq/damping/amplitude/stability/lead/tracker) |
| `pnpm run build` | PASS |
| `pnpm test` | 726 tes: 719 lulus, 3 gagal, 4 dilewati |
| Uji visual browser (Electron + dev server) | PASS: No Bag, No Hoodie, Base Body, Socks Only |
| Komposit statis semua toggle | PASS: `final_review/verify2/00_full` .. `17_torso_no_jacket_only` |

Warning audit:
- `EYE_FRAMING_OUT_OF_RANGE` (0.087): pembanding untuk model bust, wajar untuk
  karakter full-body. Sudah ada sebelumnya.
- `DUPLICATE_OVERLAP_PAIR` `jacket_torso` <-> `pocket`: muncul karena kain di
  belakang kantong kini diisi penuh (sebelumnya lubang transparan). Ini disengaja;
  kantong tetap detail terpisah di atas hoodie.

## 6. Pengujian yang gagal dan alasannya
Tiga kegagalan sama dengan kondisi awal, tidak ada yang baru:
1. `tests/ciScripts.test.mjs` (2 tes): regex membaca `pr-check.yml` dengan `\n`,
   sedangkan checkout Windows memakai CRLF (`core.autocrlf=true`). Di CI Linux
   file ber-LF sehingga lulus. Ini masalah lingkungan Windows, bukan kode proyek.
   Tes tidak diubah.
2. `auditRigDirectory ... symlink escapes`: membuat symlink di Windows butuh
   Developer Mode atau hak administrator (`EPERM`). Ini batasan lingkungan,
   bukan kode. Tes tidak diubah.

## 7. Screenshot hasil akhir
- `assets/ohto-ai/work/final_review/verify2/` - komposit dari paket final:
  `00_full`, `01_no_bangs`, `02_no_hair`, `03_no_hoodie`, `04_no_shorts`,
  `05_no_bag`, `06_base_body`, `07_no_face`, `08_face_no_bangs`, `09_face`,
  `10_eyes`, `12_socks`, `13_legs_only`, `14_torso`, `15_torso_no_hoodie`,
  `16_torso_no_bag`, `17_torso_no_jacket_only`.
- `assets/ohto-ai/work/final_review/browser_final/` - tangkapan aplikasi
  berjalan: `01_neutral`, `03_no_bag`, `05_no_hoodie`, `07_base_body`, dan versi
  `_settled` (frame setelah render diterapkan).
- `assets/ohto-ai/work/final_review/browser_after/` - 15 pose parameter
  (yaw, pitch, roll, blink, wink, mouth, arms, gaze, body).
- Perbandingan sebelum revisi: `final_review/clothing/` dan `final_review/poses/`.

## 8. Masalah yang masih tersisa
- Tangan kiri (sisi kanan kanvas) terpotong tepi kanvas (25 px) karena panel
  sumber juga terpotong; tidak bisa dipulihkan tanpa memperlebar kanvas.
- Sisa kecil: potongan hem gelap tipis di atas `shorts` saat hoodie disembunyikan,
  bintik biru kecil di pinggul pada base body, dan tepi garis kaki yang masih
  bergerigi halus.
- Mata asimetris mengikuti ilustrasi sumber; tidak ada layer alis karena poni
  menutup dahi pada desain.
- Tampilan statis menampilkan semua layer mulut/kelopak sekaligus; di runtime
  layer itu diatur oleh parameter.
- Webcam tracking dan lip-sync audio belum bisa diuji di sini.
- Kanvas 403 px membuat sensitivitas mesh terbatas pada zoom tinggi.

## 9. Rekomendasi tahap berikutnya
- Perlebar kanvas/sumbu agar lengan kiri tidak terpotong (perlu ekstraksi ulang
  dari master, ubah semua bounds/pivot dengan hati-hati).
- Tingkatkan kualitas mata dari close-up desain (pisahkan pupil, highlight, bulu
  mata sebagai layer terpisah).
- Tambahkan layer alis opsional yang hanya tampil bila poni disembunyikan.
- Jalankan `capture-motion`/`review-motion` untuk gerbang gerak penuh sebelum PR.

# Deployment Cloudflare - analisis

Tidak ada log Actions di repository ini, jadi penyebab pasti tidak bisa
dipastikan. Berdasarkan konfigurasi aktual:
- `.github/workflows/deploy.yml` memerlukan secret `CLOUDFLARE_API_TOKEN`
  (Workers Scripts Edit) dan `CLOUDFLARE_ACCOUNT_ID`. Jika salah satu kosong,
  `cloudflare/wrangler-action` akan gagal.
- `wrangler` tidak dideklarasikan di `package.json`/`pnpm-lock.yaml`; jika action
  mengandalkan instalasi proyek, langkah deploy gagal dengan "wrangler not found".
- `config/wrangler.jsonc` memakai Durable Object `PresenceRoom` dengan
  `new_sqlite_classes`. Durable Objects memerlukan paket Workers berbayar; akun
  gratis akan ditolak saat deploy.
- `compatibility_date` 2026-12-09 valid (bukan tanggal masa depan pada
  hari ini, 2026-12-23).
Tindakan pemilik: buka log Actions, pastikan kedua secret terisi, pastikan akun
mendukung Durable Objects, dan tambahkan `wrangler` sebagai devDependency atau
pin `wranglerVersion` di action bila errornya "wrangler not found". Token/secret
tidak dibuat atau diubah dari sini.
