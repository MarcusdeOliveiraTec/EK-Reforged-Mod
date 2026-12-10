# REV07 controls — status and reproducible intake

## Evidence available on 2026-12-10

The repository contains no REV06 APK, DEX, decoded smali, or prior control
patch. The requested remote branch `fix/rev07-controls` was absent after
`git fetch origin --prune`; this working branch was created locally from
`origin/main` (`0ca7bbccfad04d7c9e016663f471884cea6602c8`).

Issue #1 and `docs/REV07.md` require an investigation of the **actual** REV06
input path. Consequently, the two symptoms are reports, not confirmed causes:

| Symptom | Plausible path requiring proof | Status |
| --- | --- | --- |
| Attack stays active after release | Android pointer lifecycle; game attack listener/state machine | not inspectable without REV06 DEX |
| Joystick stays active after release | Android pointer lifecycle; Scene2D `Touchpad`; movement consumer | not inspectable without REV06 DEX |

The Sorrow `integration/xp80-final` branch was checked only as a reference.
Its README says its proposed changes had not been implemented or validated;
it therefore supplies no compatible patch or established fix for REV06.

## Minimum private input needed

Do **not** provide an APK if the extracted DEX volumes are available. Supply a
private local directory containing every `classes*.dex` volume from the exact
REV06 build. All volumes are required initially: DEX partitioning is a build
detail, and `AndroidInput`, `AndroidMultiTouchHandler`, `Touchpad`, game attack
listeners, and movement code can be in different volumes. The minimum subset
can only be reduced after the inventory locates every consumer.

Exact expected byte sizes and SHA-256 values cannot be invented. Generate the
authoritative expected manifest from that supplied build:

```sh
python3 scripts/check_rev06_dex.py /private/rev06/dex \
  --manifest local/rev06-dex-manifest.json
```

The manifest contains only names, sizes, DEX version and SHA-256, never DEX
contents. It rejects malformed headers and mismatched `file_size` fields.

## Static analysis sequence (no APK publication)

1. Extract locally with `scripts/extract_dex.py` or provide the DEX directory.
2. Run the manifest command above and retain it privately as the REV06 base
   identity.
3. Decompile each volume locally using the approved toolchain.
4. Run:

   ```sh
   python3 scripts/inspect_rev06_controls.py local/rev06/smali \
     --output local/rev06-controls-inventory.json
   ```

5. Inspect actual methods for `ACTION_UP`, `ACTION_POINTER_UP`, `ACTION_CANCEL`,
   focus/pause/resume, pointer IDs, attack state and movement vector ownership.
6. Design a minimal patch only after the inventory proves which class owns each
   state. Validate pre/post smali, rebuild DEX, and compare all unrelated DEX
   hashes before any physical test.

## Required regression matrix after real-code analysis

- Single tap attack: release yields exactly one release transition.
- Intentional hold attack: remains active until its owning pointer releases.
- Two fingers: movement plus attack/skill, releasing either pointer changes only
  that control.
- `ACTION_POINTER_UP`, `ACTION_UP`, `ACTION_CANCEL`, focus loss, pause/resume,
  inventory open/close while touching.
- Pointer-slot reuse after cancellation and after resume.
- No synthetic click/action after a cancellation.

None of these tests has been run: the executable REV06 code is absent. No fix
is claimed, and no equipment, attribute, enemy, economy, translation, save or
proprietary asset was touched.
