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
