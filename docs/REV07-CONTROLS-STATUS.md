# REV07 controls — status and reproducible intake

## Evidence and implementation on 2026-12-10

The repository contains no APK or decoded smali. The requested remote branch
`fix/rev07-controls` was absent after
`git fetch origin --prune`; this working branch was created locally from
`origin/main` (`0ca7bbccfad04d7c9e016663f471884cea6602c8`).

The supplied private REV06 DEX was validated before analysis:

| Field | Value |
| --- | --- |
| volume | `classes.dex` |
| DEX version | 035 |
| size | 4,188,300 bytes |
| SHA-256 | `c3b36193f845596a0eb7f0feb83748190e549195561b8d585e1fd1fb029b6d53` |

The exact cause is in `AndroidMultiTouchHandler.onTouch`: `ACTION_CANCEL`
was dispatched through the same branch as `ACTION_UP`, `ACTION_OUTSIDE`, and
`ACTION_POINTER_UP`. It released only the action-index pointer (index zero for
cancel) and left every other active pointer in `realId`, `touched` and `button`.
The renderer subsequently never delivered `touchUp` to the owning Scene2D
listener. This is a concrete cause of both reported symptoms. Opening inventory
interrupts the attack because its UI transition clears the captured focus/state;
it is not a valid release path.

| Symptom | Plausible path requiring proof | Status |
| --- | --- | --- |
| Attack stays active after cancellation | Missing `touchUp` for non-index-zero active pointers | corrected in private DEX |
| Joystick stays active after cancellation | Same backend defect; Touchpad did not track owner pointer | corrected in private DEX |

The Sorrow `integration/xp80-final` branch was checked only as a reference.
Its README says its proposed changes had not been implemented or validated;
it therefore supplies no compatible patch or established fix for REV06.

## Implemented private DEX changes

- `AndroidMultiTouchHandler.cancelAllTouches(AndroidInput,long)` emits exactly
  one queued type-1 (`touchUp`) event for each slot with a real active ID and a
  valid button, then clears `realId`, `touched`, `button`, `deltaX` and `deltaY`.
- `ACTION_CANCEL` invokes that routine instead of treating the cancel as a
  single-pointer release. `ACTION_UP` and `ACTION_POINTER_UP` retain their
  original single-pointer behavior.
- `AndroidInput.onPause()` enters its existing input monitor, invokes the same
  routine, and only then performs its existing array cleanup. The queue is not
  cleared by `onPause` or `onResume`; `processEvents()` consumes the queued
  releases after rendering resumes.
- `Touchpad` records `activePointer` only after accepting `touchDown`; drag and
  release from a different pointer are ignored, and the owner is reset to `-1`
  on its release. This preserves simultaneous movement and attack/skill fingers.

The private output is DEX 035, 4,188,644 bytes, SHA-256
`48c5a3551e631a5fa4d8a709d4fc7b651fc95f343528e4a8f52507d5bb45dfe9`.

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

Static validation completed: base and output headers/declared sizes validate,
the fixed DEX can be disassembled again, and the expected patched methods and
field are present. A physical Android regression pass remains mandatory; no APK
was built or installed. No equipment, attribute, enemy, economy, translation,
save or proprietary asset was altered in the repository.

## Post-homologation crash investigation

The first physical build closed before loading. This is not treated as a control
result. Four private DEX files have been generated from the same original-smali
tree to isolate ART/toolchain versus each patch layer:

| Variant | Contents | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| A | Original only, baksmali/smali round trip | 4,188,300 | `ec2d913581a9ac7393e1444437a52aea3701ec81500724fe470f558ffe06f5a2` |
| B | A + collective `ACTION_CANCEL` release | 4,188,560 | `368fdc8112bd79d0441426f64ae91da0522764d6a01e56e6451524545de0c80e` |
| C | B + synchronized `onPause` release | 4,188,604 | `c36f4df898091baf814985e0dded19d548933ee889d42cb6a267e3400d5323b3` |
| D | C + Touchpad pointer ownership | 4,188,644 | `7fbd101aa5ef21dba58358864163a9188714311a58905b8afdaf2b7b7e75b2f6` |

The round-tripped A was disassembled again and compared recursively with the
original decoded smali: the diff is empty. All four variants were also accepted
by JADX. Neither result validates ART verification.

Homologate A, then B, C and D in that exact order, installing only a build that
changes `classes.dex` each time. If A fails, stop: the Smali 2.5.2 DEX writer is
not compatible with this runtime/build even without a functional patch. If B
fails after A opens, the failure is in the collective-cancel method. If C fails,
the pause monitor/call is implicated; if D fails, the Touchpad field/listener is
implicated.

Capture the failure before the next launch with:

```sh
adb logcat -c
adb logcat -v threadtime AndroidRuntime:E art:E dex2oat:E linker:E ActivityManager:I '*:S'
```

Then launch the game once and save the complete `FATAL EXCEPTION`,
`VerifyError`, `Verifier rejected class`, `NoSuchMethodError`, or
`IncompatibleClassChangeError` section, including the first `Caused by` line.

## Homologation result and B2

Physical testing established that the original and A start normally, while B
closes during startup. C was not tested because it contains B; D also closes,
but is not evidence against Touchpad because it includes B. Work on pause and
Touchpad is suspended.

Instruction review of B found no static register overflow: `onTouch` uses a
23-register frame; its long timestamp remains a valid consecutive pair, and
the added helper has a 10-register frame with its wide parameter in the final
two parameter registers. The short-form invoke carries receiver, input object
and both words of the long (four registers total). The helper's branches reach
only initialized values, and it remains inside the original input monitor.
Static tools cannot prove ART acceptance.

The one avoidable ABI change in B was a new **public virtual** method invoked
with `invoke-virtual`. B2 makes the exact same helper private and invokes it
with `invoke-direct`, matching a same-class helper call and avoiding any virtual
dispatch/vtable change. It includes no `onPause` or Touchpad modification.

| Variant | Bytes | SHA-256 | Difference from B |
| --- | ---: | --- | --- |
| B2 | 4,188,560 | `068d969abe467fba697670f9e001e44cfe6c20818ff77c4167350b4934f55732` | `cancelAllTouches` is private; its sole call uses `invoke-direct` instead of `invoke-virtual` |

If B2 still closes, capture logcat before making further changes. The simplest
non-root procedure is Developer options → USB debugging, then on a computer
with Platform Tools:

```sh
adb devices
adb logcat -c
adb logcat -v threadtime AndroidRuntime:E art:E dex2oat:E linker:E ActivityManager:I '*:S'
```

Start the application once, copy the terminal output, and stop with `Ctrl-C`.
