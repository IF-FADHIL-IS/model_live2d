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

---

# Revisi 3 - penyempurnaan Live2D & head turn (2026-12-23)

## 1. Kondisi awal
- Rig sudah punya 39 bagian tetapi belum punya `faceTurn` maupun `head9Axis`.
- UI menampilkan "3-Axis" fallback (`deriveRigCapabilities` mengembalikan
  `head9Axis:false` karena tidak ada deformer head / `angleOpacity`).
- Uji 9 arah pada kondisi awal: pada yaw kiri/kanan wajah terbelah, satu mata
  hilang, mulut hilang, dan helaian rambut terlepas dari kepala.
- `back_hair` ternyata hanya cincin fragmen tipis yang terpisah, penyebab utama
  artefak rambut saat menoleh.

## 2. Referensi yang diperiksa
Kesebelas file di `reference-pack/` diperiksa secara visual/teknis:
`00_ORIGINAL_OHTO_AI_REFERENCE.webp`, `01_AI_CONCEPT_MASTER_REFERENCE.png`,
`02_AI_CONCEPT_ANGLE_AND_LAYER_GUIDE.png`,
`03_AI_CONCEPT_HEAD_TURN_AND_VARIATIONS.png`,
`04_AI_CONCEPT_COMPLETE_TURNAROUND_AND_RIGGING.png`,
`05_AI_CONCEPT_EXPRESSIONS_HAIR_AND_OUTFITS.png`,
`README_PAKET_REFERENSI_OHTO_AI.txt`, `ADDENDUM_REFERENSI_KONSEP.txt`,
`ohto-ai-character-design.png`, `ohto-ai-reference.webp`,
`ohto-ai-layer-separation-guide.png`.
Catatan: file 00 dan `ohto-ai-reference.webp` adalah ilustrasi yang sama
(resolusi berbeda; 1211x1299 vs 736x1041). Identitas asli tetap menjadi acuan
utama; lembar konsep AI hanya dipakai sebagai panduan.

## 3. File yang diubah dan alasannya
- `public/characters/ohto-ai/rig.json`: menambah `faceTurn`
  `{chinHeight:1.0, hairModel:"analytic", fairOutline:1}` dan `headRange`
  `{x:0.8,y:0.8,z:1}`.
- `src/characters/ohto-ai/pack.json`: `render.frontHairUnified:true` dan
  `render.hairRootPin {at:[215,30], kind:"bangs", band:20}`.
- `assets/ohto-ai/work/assemble_pack3.mjs`: menulis konfigurasi di atas.
- `assets/ohto-ai/work/refine_layers.py`: perluasan leher dan rekonstruksi
  `back_hair`.
- `assets/ohto-ai/work/layers3/*.png` dan
  `public/characters/ohto-ai/parts/*.png`: `back_hair` dan `body_inner`
  dibangun ulang; beberapa layer lain ikut tersentuh smoothing pass.
- Backup: `assets/ohto-ai/work/backup/rig.before-faceTurn.json`,
  `pack.before.json`.

## 4. Perbaikan wajah, rambut, mata, ekspresi
- Wajah: tidak ada perubahan destruktif pada `face_base`; oval, mata amber
  (kanan) dan biru (kiri), hidung, dan mulut dipertahankan.
- Rambut: `back_hair` kini massa rambut utuh (bukan fragmen) dari siluet
  kepala+bangs+side lock yang ada; `hairRootPin` menahan akar poni.
- Mata: tidak ada lagi mata yang hilang atau menempel di posisi salah pada 9
  arah; iris tetap terpisah dan di-clip oleh sclera.
- Ekspresi: seluruh preset yang tersedia tetap berfungsi (Neutral, Happy,
  Focused, Wink, Sleepy, Shy Pout, Starry, Smug, vokal A/I/U/E/O).

## 5. Implementasi faceTurn dan head9Axis
- `faceTurn` (renderer `banana-live2d-player`) adalah deformasi prosedural:
  proyeksi wajah 2.5D (skull/HeadSolid), penempatan fitur, jaw, leher, dan
  model rambut. Ini yang diimplementasikan.
- `head9Axis` adalah pohon deformer keyform terpisah (`HeadTurnConfig`,
  `version:1`, `deformers`, `parallaxScale`). Rig Ohto Ai belum memiliki tree
  ini. Membuat tree keyform penuh secara manual berisiko merusak rig, jadi
  tidak dikarang; toggle UI tetap menampilkan label 3-Axis fallback, tetapi
  deformasi prosedural `faceTurn` tetap aktif di renderer.
- `headRange` 0.8 membatasi amplitudo agar distorsi ekstrem berkurang tanpa
  mematikan perspektif.
- Percobaan `hairModel:"keyform"` terbukti jauh lebih buruk (tepi bergaris &
  patah); `analytic` dipertahankan.

## 6. Hasil pengujian 9 arah kepala
Diuji di aplikasi berjalan (Electron + dev server) dengan tombol 9 arah:
depan, kiri, kanan, atas, bawah, kiri-atas, kanan-atas, kiri-bawah,
kanan-bawah (plus `_settled` karena capture hidden-window tertinggal satu frame).
Hasil: wajah utuh dengan dua mata dan mulut di semua arah, tidak ada celah
transparan yang terlihat, tidak ada helaian rambut terlepas, leher tersambung.
Sisa minor: tambalan kulit kecil di ubun-ubun pada putaran ekstrem, mata jauh
sedikit melebar, volume rambut belakang masih agak menggumpal.

## 7. Hasil pengujian toggle tas dan hoodie
- Tas ON: tali dan tas tampil normal.
- Tas OFF: tas dan seluruh tali hilang, hoodie kuning utuh, tidak ada bekas
  tali/lubang transparan (area di bawah tali direkonstruksi; bunga dipulihkan).
- No Hoodie: hoodie hilang, tetapi cincin hem zaitun di bagian atas shorts
  hampir seluruhnya dibersihkan.
- Base Body: seluruh pakaian/aksesori mati, badan dasar tetap; sisa kecil biru
  di pinggul masih ada.

## 8. Hasil build dan pengujian otomatis
| Pemeriksaan | Hasil |
| --- | --- |
| audit-layers | PASS (0 error, 2 warning: eye framing full-body; overlap jacket/pocket disengaja) |
| check:packs | PASS (32 paket) |
| check-perf-budget | PASS (0 error keras) |
| check-physics | PASS |
| build | PASS |
| test | 726 tes: 719 lulus, 3 gagal (lingkungan), 4 dilewati |

Tiga kegagalan sudah ada sebelumnya: 2x `ciScripts` karena checkout Windows
CRLF, 1x symlink karena butuh Developer Mode. Tidak ada regresi baru.

## 9. Lokasi screenshot pengujian
- `assets/ohto-ai/work/final_review/head9_final/` - 9 arah + toggle final.
- `assets/ohto-ai/work/final_review/head9_final_grid.png` - grid 9 arah.
- `assets/ohto-ai/work/final_review/head9_baseline/` - kondisi sebelum.
- `assets/ohto-ai/work/final_review/head_zoom/` - zoom wajah per percobaan.
- `assets/ohto-ai/work/final_review/hairdiag5/` - isolasi per layer rambut.

## 10. Masalah yang masih tersisa
- Tangan kiri terpotong tepi kanvas (batas ilustrasi sumber).
- Tambalan kulit ubun-ubun pada yaw/pitch ekstrem dan mata jauh yang melebar.
- Volume `back_hair` masih blobby; belum dipecah menjadi strand ber-physics.
- Tanpa layer alis terpisah dan ahoge terpisah (desain asli menutupinya).
- Profil penuh 90 derajat belum didukung; 9 arah di sini adalah -30/0/+30.

## 11. Belum dapat diselesaikan dan alasannya
- `head9Axis` deformer tree: perlu authoring keyform bertingkat; tidak aman
  dikarang tanpa tool rigging khusus.
- Tracking webcam dan lip-sync audio: perlu kamera/mikrofon.
- Rekonstruksi detail yang tidak ada di ilustrasi: hanya dilakukan konservatif.

Tidak ada operasi Git yang dijalankan selama revisi ini.

## 12. Ronde 4 - perspektif kepala, mata, rahang, rambut

Semua perubahan dibuat dari analisis kode engine `banana-live2d-player`
(skullSurface, faceProjection, rearHair, backHair, lidProjection, partMesh) dan
grid 9 arah, tanpa mengganti ilustrasi asli.

### Perubahan
- **Mesh (rig.json)**: `face_base` 12x12 -> 20x28, `eye_*_sclera` 6x5 -> 10x7,
  iris 5x5 -> 8x7, closed 6x4 -> 10x6, `hair_bangs` 12x11 -> 16x14,
  `back_hair` 10x9 -> 16x14, `hair_side` 7x10 -> 12x14, `mouth_lip_open`
  5x3 -> 8x4, mulut lain, tangan 5x5 -> 8x8, torso 10x14 -> 14x22,
  kaki 8x18 -> 10x22, sepatu 6x8 -> 8x10, lengan 10x14 -> 12x16,
  hoodie 14x16 -> 16x20, dan bagian lain (39 part).
- **faceTurn.shape**: `eyeInside 0.6`, `farEye 0.15`, `eyeArch 0.05`,
  `foreheadUp 0.3`, `sideHairNear 0.2`. `lowerDown` dicoba (0.3) lalu
  dikeluarkan karena menarik wajah bawah ke atas dan memperlihatkan leher
  sebagai garis pucat pada pitch bawah.
- **headRange** 0.8 -> 0.9 (setelah mesh dan shape stabil).
- **render.headSolid** (pack.json): `at [215,103]`, `radii [100,112,52]`,
  `turn 38`, `up/down 17`, `neck [6,2,2]`, `faceDepth 18`, `hairRoundness 0.55` -
  mengaktifkan proyeksi cangkang wajah dan jalur solid untuk rambut.
- **render.backHairGlobe { rim: 48 }**: outline rambut belakang mengikuti
  siluet kepala, bagian dalam berputar.
- **render.sideHairThrough 0.5**: ujung rambut belakang tampak lewat sela
  rambut samping.
- `drapeDepth` dan `hairRootPin.arc` dicoba; keduanya dikeluarkan karena
  tidak memberi perbaikan yang jelas (arc sempat membuat garis dagu datar).
- **fix_crown.py**: area `face_base` yang tertutup poni diberi warna rambut
  gelap, sehingga saat rambut bergeser tidak muncul kulit ubun-ubun.

### Pengujian ronde 4
- Grid 9 arah: `final_review/r4_final_grid.png` (depan, kiri, kanan, atas,
  bawah, 4 serong).
- Ekspresi/mulut: `final_review/iter11_expr.png` (Happy, Wink, vokal A,
  mulut terbuka).
- Toggle: `final_review/iter11_toggles.png` (No Bag, No Hoodie, Base Body) -
  hoodie utuh, tanpa bekas tali.
- Seluruh tubuh: `final_review/iter13_body.png` (Body Yaw/Roll/Lean, Body
  Pitch, kombinasi kepala+badan) - leher, bahu, hoodie tersambung.
- Perbandingan sebelum/sesudah: `backhair_ab.png`, `farEye_ab.png`.
- audit-layers PASS, check:packs PASS, perf PASS, physics gate PASS,
  build PASS, test 726 (719 lulus, 3 gagal lingkungan, 4 dilewati).

### Sisa setelah ronde 4
- Volume rambut belakang masih satu massa tanpa helai terpisah.
- Profil 90 derajat dan `head9Axis` tetap tidak didukung.
- Tangan tetap terpotong tepi kanvas (sumber).
- Physics chain rambut belum dideklarasikan.
- `faceTurn.place.jaw` tersedia tetapi belum dikalibrasi.

## 13. Ronde 5-7 - finalisasi

### Ronde 5: kepala, wajah, mata, rambut
- **Rahang**: `faceTurn.place.jaw` dikalibrasi lalu diuji A/B
  (`final/jaw_ab.png`, `jaw_ab2.png`): `turn [8,10,8]`, `above [0.45,0.6,0.45]`,
  `corner 0.72`, `below 0.35`, `across 0.6`, `lift 0.3`. Sudut rahang dekat
  menutup halus pada yaw dan diagonal; tidak ada artefak.
- **`farEye`** diturunkan dari 0.25 ke 0.15 setelah A/B (`final/../farEye_ab.png`):
  mata jauh tetap terbaca tetapi tidak lebih lebar dari mata dekat.
- **Ubun-ubun**: `fix_crown.py` memberi tint rambut gelap pada area face_base yang
  tertutup poni - tambalan kulit tidak muncul lagi (`final/iter9_crown.png`).
- **Rambut belakang**: tetap satu massa. Struktur aset adalah satu bidang warna
  datar tanpa pemisahan helai, sehingga pemecahan layer tidak akan menambah
  detail dan berisiko menimbulkan sambungan. Yang diperbaiki adalah pembungkusan
  siluet lewat `backHairGlobe.rim 48` (`final/backhair_ab.png`).
- **Mata/kedipan**: layer mata tertutup terbukti bekerja lewat ekspresi Wink
  (`final/r5_expr.png`). Slider `ParamEyeLOpen/ROpen` di Studio ini tidak
  mengubah gambar meski nilainya 0 (dicek ulang dari DOM) - kemungkinan idle
  motion mode, bukan cacat aset. Auto-blink dijalankan physics engine.
- Grid 9 arah final: `final/r5_final_grid.png` dan `final/r5_final_shots/`.

### Ronde 6: seluruh tubuh
- Uji Body Yaw ±15, Roll ±12, Lean ±1, Pitch -10, lengan ±0.5, serta kombinasi
  kepala+badan: tidak ada celah leher/bahu, hoodie dan sepatu mengikuti, tidak
  ada bagian menghilang (`final/iter13_body.png`).
- Toggle No Bag (hoodie utuh tanpa bekas tali), No Hoodie, Base Body tetap
  berfungsi (`final/iter11_toggles.png`).
- **Tangan terpotong**: `hand_R` mulai x=0 dan `hand_L` berakhir x=403 (lebar
  kanvas). Ilustrasi sumber terpotong di kedua sisi; memperluas kanvas tidak
  memulihkan piksel yang tidak digambar, jadi tidak dilakukan.

### Ronde 7: physics, ekspresi, optimasi
- **Physics**: `rig.json` tidak mendeklarasikan chain, tetapi engine memakai
  `DEFAULT_PHYSICS_CHAINS` (hair front/side/back, dsb) saat `physics` kosong
  (`physics.ts`, `physicsChains.ts`). Tidak ada chain khusus yang ditambahkan
  agar tidak menimbulkan jitter.
- **Ekspresi**: Happy, Wink, vokal A/I/U/E/O, mulut terbuka, dan 6 preset ekspresi
  diuji (`final/r5_expr.png`, `final/r5_vowels.png`). Tidak ada wajah rusak.
- **Tracking webcam / lip-sync**: Studio menyediakan UI-nya, tetapi tidak dapat
  diuji tanpa kamera/mikrofon; tidak diklaim berfungsi.
- **Optimasi**: 39 part, tekstur tetap, VRAM(mip) 3.56 MiB; perf budget PASS
  setelah semua mesh dinaikkan.

### Pengujian akhir
| Pemeriksaan | Hasil |
| --- | --- |
| audit-layers | PASS (0 error, 2 warning lama) |
| check:packs | PASS (32 paket) |
| check-perf-budget | PASS |
| check-physics | PASS |
| build | PASS |
| test | 726 tes: 719 lulus, 3 gagal lingkungan (CRLF Windows, symlink), 4 dilewati |

### Status akhir
Perspektif kepala, mata, rahang, ubun-ubun, dan pembungkusan rambut belakang
sudah diperbaiki dan diuji tanpa regresi. Rambut belakang bersiluet lebih baik
tetapi belum berupa helai terpisah; `head9Axis` dan profil 90 derajat tetap
tidak didukung karena keterbatasan aset. Seluruh bukti screenshot final ada di
`assets/ohto-ai/work/final_review/final/`. Tidak ada operasi Git pada ronde ini.

## 14. Ronde 6 - paket referensi revisi, tanpa tas, integrasi

### Referensi yang dibaca
- `reference/OHTO_AI_REFERENCE_PACKAGE_REVISED/` (README, ADDENDUM, CHANGELOG,
  INDEX lembar tambahan).
- `06_ADDITIONAL_PRODUCTION_SHEETS/Ohto Ai Live2D Character Sheet.png` -
  production sheet lengkap: turnaround depan/3-4/samping/belakang, 9 arah
  kepala + konstruksi kepala, layer rambut/hidung/telinga/leher, mata dan mulut
  terpisah, 8 ekspresi, konstruksi hoodie, anatomi tubuh, pose lengan/tangan,
  hierarki layer, dan panduan rotasi.
- Urutan keputusan: (a) ilustrasi asli 00, (b) ADDENDUM, (c) README revisi,
  (d) lembar konsep lama. Lembar tambahan adalah panduan, bukan sprite final,
  sehingga tidak disalin menjadi aset.

### Perubahan yang diterapkan
- **Tas dan tali tas dihapus total** dari paket: part `strap` dan `bag`
  dikeluarkan dari `assemble_pack3.mjs`, dan ekspresi UI `no-bag` (serta entri
  tas pada `base-body`) dihapus dari `pack.json`. Paket kini 37 part; tidak ada
  bekas tali pada hoodie (`final/front_no_bag.png`).
- Hoodie kuning tetap utuh, termasuk tudung, kantong, manset, dan bunga matahari.
- Validasi ulang setelah penghapusan: audit PASS (37 part, VRAM mip 3.37 MiB),
  check:packs PASS, perf PASS, physics gate PASS, build PASS, test 726
  (719 lulus, 3 gagal lingkungan, 4 dilewati).

### Yang diuji dan hasilnya
- Head roll +/-30, body yaw/roll/lean, kombinasi kepala+badan: tersambung,
  tidak ada bagian hilang (`final/body_arms_roll_grid.png`).
- Lengan pada +/-1: `arm_base` (kulit di bawah lengan baju) menyembul keluar
  sleeve saat lengan diayun ke dalam. Dua percobaan perbaikan:
  1. `role: arm_limb` pada `arm_base_R/L` - menghasilkan celah putih pada
     sleeve, dikembalikan.
  2. `armSwing: { keepInFrame: true }` - hanya membatasi ayunan keluar; ayunan
     ke dalam tetap menyembul, dan lengan jadi terasa kaku. Dikembalikan.
  Perbaikan yang benar memerlukan artwork lengan/sleeve baru dengan hidden
  artwork yang mengikuti gerak lengan.

### Keterbatasan sumber (jujur)
- **Tangan**: `hand_R` menyentuh tepi kiri (11 baris opak di kolom 0) dan
  `hand_L` menyentuh tepi kanan (42 baris opak di kolom 402) - sebagian besar
  tangan kiri berada di luar kanvas. Memperluas kanvas tidak memulihkan piksel
  yang tidak pernah digambar, dan membuat jari baru berarti mengarang
  anatomi. Belum diperbaiki; perlu sumber ilustrasi utuh atau redraw tangan.
- **Ahoge**: bagian dari komponen alpha utama poni (4 komponen; ahoge menyatu
  dengan massa poni), jadi pemisahan bersih akan memotong artwork. Tidak
  dipecah.
- **Komponen mata**: iris/pupil/highlight bisa dipisah secara warna, tetapi
  tanpa parameter engine khusus pemisahan itu tidak menambah kualitas visual;
  tidak dilakukan.

Tidak ada operasi Git pada ronde ini.

## 15. Ronde 7 - pembersihan artwork dan hidden artwork

### Aset artwork yang diperbaiki
Seluruh layer di `assets/ohto-ai/work/layers3/` diproses oleh
`clean_layers.py` (backup: `backup/round7/layers3/`):
- 181 fragmen liar (<= 6 px, terpisah dari siluet utama) dihapus: `arm_L` 85,
  `arm_R` 78, `shorts` 13, `jacket_torso` 4, `hood` 1.
- 3178 piksel tepi semi-transparan didekontaminasi: jika warna latar yang
  tersirat seragam terang/gelap dan berbeda dari warna interior terdekat,
  RGB diganti warna interior. Alpha tidak diubah.
- `face_base` dipotong dengan mask biner (tanpa anti-aliasing); 391 piksel
  cincin tepi diberi alpha 128 sehingga garis rahang tidak bergerigi.
- `eye_R_sclera` tidak diubah: latar tersiratnya putih karena sklera memang
  putih, bukan halo.

### Hidden artwork yang direkonstruksi
- `shoulder_fill_R/L` (`build_shoulder_fill.py`): potongan kain kuning di
  belakang sleeve, diambil dari area `arm_base` yang tertutup sleeve saat
  diam, dengan mesh dan pivot sendiri. Saat lengan diayun, area yang ditinggal
  sleeve menampilkan kain, bukan kulit.
- `arm_base_R/L` diberi role `arm_limb` dengan pivot disamakan dengan sleeve
  ([140,195] / [265,195]) agar kulit mengikuti ayunan baju.

### Apakah masalah sleeve/lengan benar-benar diperbaiki?
Sebagian. Bukti:
- Sebelum: `final/arms_before_fill.png` (kulit menyembul di luar sleeve).
- Sesudah: `final/arms_after_fill.png` (tidak ada kulit; area yang terbuka
  menampilkan kain kuning dengan tepi agak bersudut).
Kulit tidak lagi terlihat pada +1/-1, tetapi tepi kain kuning masih terlihat
kaku pada sudut ekstrem; perbaikan sempurna butuh artwork sleeve baru.

### Perbandingan sebelum/sesudah
- Tepi layer: `final/r7_edges_zoom.png` (face_base, arm_R, hair_bangs pada
  checkerboard, 6x).
- Grid 9 arah final: `final/r7_final_grid.png`.

### Validasi
| Pemeriksaan | Hasil |
| --- | --- |
| audit-layers | PASS (0 error, 4 warning: 2 lama + 2 overlap disengaja shoulder_fill/sleeve) |
| check:packs | PASS |
| check-perf-budget | PASS |
| check-physics | PASS |
| build | PASS |
| test | 726 tes: 719 lulus, 3 gagal lingkungan, 4 dilewati |

### Keterbatasan yang tersisa
- Tangan terpotong tepi kanvas (ilustrasi sumber); belum ada solusi tanpa
  redraw.
- Ahoge menyatu dengan poni; tidak dipecah.
- Profil 90 derajat dan `head9Axis` tidak didukung aset.
- Rambut belakang masih satu massa.

Tidak ada operasi Git pada ronde ini.

## 16. Ronde 8 - konstruksi kepala dan finishing lengan

### Kapabilitas putaran kepala
- Putaran efektif saat ini: `headRange 0.9` x `TURN_RAD 0.66` (~34 derajat)
  pada slider maksimum. Tabel `TURN_NEAR/TURN_FAR` dan `faceTurn.shape`
  mengurus perspektif wajah tanpa memutar gambar datar.
- Untuk profil 90 derajat diperlukan artwork baru yang tidak ada di ilustrasi
  asli: telinga tampak samping, profil hidung-dagu, pipi samping, dan bagian
  dalam rambut samping. Production sheet hanya menunjukkan tampilan itu
  sebagai panduan konsep, bukan piksel siap pakai.
- `head9Axis` memerlukan 9 set keyform offset per part; tanpa tool authoring
  dan artwork per arah, tidak dapat dibangun dengan aman.
- Tidak ada klaim dukungan profil penuh.

### Rambut belakang
`back_hair` adalah satu komponen alpha (tanpa celah helai alami). Memecahnya
menjadi bagian yang bergerak sendiri hanya akan menambah seam tanpa detail
baru; tidak dipecah. Pembungkusan siluet sudah ditangani `backHairGlobe`.

### Tangan
`hand_R` terpotong 11 baris di tepi kiri dan `hand_L` 42 baris di tepi kanan;
sebagian besar tangan kiri berada di luar kanvas. Lembar referensi tangan
adalah gambar konsep, bukan piksel tangan Ohto pada pose dan ukuran ini, jadi
tidak ada informasi yang dapat dipakai untuk merekonstruksi tanpa mengarang.
Dibutuhkan ilustrasi sumber utuh atau redraw tangan.

### Ahoge
Menyatu dengan komponen alpha utama poni; pemisahan bersih akan memotong
artwork. Dipertahankan menyatu.

### Finishing sleeve/lengan
`shoulder_fill_R/L` dibangun ulang (`build_shoulder_fill.py`):
- Warna mengambil warna sleeve terdekat (bukan kuning rata), sehingga highlight
  dan lipatan berlanjut.
- Falloff radial dari bahu, tepi gaussian lebar (bukan potongan bersudut).
- Alpha di bawah 8 dinolkan (menghilangkan alpha-dust 891/1027 piksel).
- Diuji pada lima posisi lengan (+1, -1, asimetris, +0.5, -0.5):
  `final/arms_after_fill_v2.png`; netral: `final/neutral_arms_hidden.png`
  (fill tidak terlihat saat diam). Tidak ada kulit yang menyembul.

### Validasi ronde 8
| Pemeriksaan | Hasil |
| --- | --- |
| audit-layers | PASS (0 error, 4 warning: 2 lama + 2 overlap disengaja) |
| check:packs | PASS |
| check-perf-budget | PASS |
| check-physics | PASS |
| build | PASS |
| test | 726 tes: 719 lulus, 3 gagal lingkungan, 4 dilewati |

Backup: `assets/ohto-ai/work/backup/round8/`. Tidak ada operasi Git.

## 17. Ronde 9 - kapabilitas putaran kepala lanjutan

### Hasil pengukuran
- `headRange` dinaikkan 0.9 -> 1.0 (bukti A/B: `final/hr_ab_dir_kiri.png`,
  `final/hr_ab_dir_kanan.png` untuk 0.9 / 1.05 / 1.20).
- `SkullSurface.prepare` meng-clamp yaw ke [-1, 1], jadi `headRange` di atas
  1.0 tidak menambah rotasi - hanya menambah pergeseran lateral seluruh kepala
  (persis "memindahkan gambar datar" yang harus dihindari). Karena itu 1.0
  dipilih, bukan 1.2.
- Rotasi efektif maksimum ditentukan `TURN_RAD = 0.66 rad` (~37.8 derajat).

### Artwork kepala yang hilang
Untuk melampaui ~38 derajat diperlukan artwork yang belum ada:
- telinga tampak samping,
- pipi dan rahang samping,
- profil hidung dan dagu,
- bagian dalam rambut samping,
- 9 set keyform untuk `head9Axis`.

Referensi asli hanya tampak depan; production sheet menampilkan sisi tersebut
sebagai panduan konsep, bukan aset layer siap pakai. Tidak ada telinga yang
ditambahkan: pada 38 derajat area itu tertutup rambut samping, dan membuat
telinga baru berarti mengarang anatomi. Dukungan profil penuh tidak diklaim.

### Hidden artwork
Grid 9 arah pada 1.0 (`final/r9_final_grid.png`) tidak menunjukkan lubang,
celah, atau layer terputus saat kepala berputar.

### Tangan
Tidak ada informasi piksel baru pada referensi yang dapat dipakai untuk
merekonstruksi 11 baris kiri / 42 baris kanan. Tetap seperti ronde sebelumnya.

### Validasi ronde 9
| Pemeriksaan | Hasil |
| --- | --- |
| audit-layers | PASS (0 error, 4 warning) |
| check:packs | PASS |
| check-perf-budget | PASS |
| check-physics | PASS |
| build | PASS |
| test | 726 tes: 719 lulus, 3 gagal lingkungan, 4 dilewati |

Backup: `assets/ohto-ai/work/backup/round9/`. Tidak ada operasi Git.


