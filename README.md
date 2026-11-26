<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/a-popp/openvr-spacecalibrator/blob/main/.github/logo_light.png?raw=true">
  <source media="(prefers-color-scheme: light)" srcset="https://github.com/a-popp/openvr-spacecalibrator/blob/main/.github/logo_dark.png?raw=true">
  <img alt="Space Calibrator" src="https://github.com/a-popp/openvr-spacecalibrator/blob/main/.github/logo.png?raw=true">
</picture>

This is a modern, maintained fork of [OpenVR Space Calibrator](https://github.com/pushrax/OpenVR-SpaceCalibrator), updated for current SteamVR/OpenVR SDK packaging and Windows build tooling.

This fork is a standalone build and does not require nor interact with the [Steam store version of Space Calibrator](https://github.com/hyblocker/OpenVR-SpaceCalibrator) created by Hyblocker. It uses its own OpenVR application key (`a-popp.SpaceCalibrator`) and removes the legacy upstream/Steam keys when it starts.

Space Calibrator synchronizes multiple SteamVR tracking spaces. It also includes [continuous calibration](#continuous-calibration), an experimental tracking mode which uses a tracker attached to the headset to keep playspaces aligned.

## Compatibility and limitations

- Windows 10/11, x64.
- The driver hooks `IVRServerDriverHost_005` and `IVRServerDriverHost_006`. If SteamVR introduces a newer host interface, the driver logs a warning and may require an update.
- The automatic calibration solver primarily estimates yaw and translation. It does not currently solve arbitrary pitch/roll alignment or automatically estimate playspace scale.
- Calibration assumes the reference and target devices remain rigidly fixed together while samples are collected.
- The mathematical basis for the original calibration routine is documented in [`math.pdf`](math.pdf).

## Installing

### Manual installation

1. Make sure SteamVR and other VR utilities are **not running**.
2. Download the latest `SpaceCalibrator-Overlay.zip` and `SpaceCalibrator-Driver.zip` files from the [Releases](https://github.com/a-popp/openvr-spacecalibrator/releases) page, or build from source (see below).
3. Extract the overlay zip into a folder such as `%LOCALAPPDATA%\SpaceCalibrator`. It contains:
   - `SpaceCalibrator.exe`
   - `openvr_api.dll`
   - `manifest.vrmanifest`
   - `icon.png`
   - `taskbar_icon.png`
   - `LICENSE` and `NOTICE`
4. Extract the driver zip. Copy the extracted `01spacecalibrator` folder into SteamVR's `drivers` folder. For example:
   ```powershell
   Copy-Item -Recurse -Force ".\01spacecalibrator" "C:\Program Files (x86)\Steam\steamapps\common\SteamVR\drivers\01spacecalibrator"
   ```
   The resulting layout must include `drivers\01spacecalibrator\driver.vrdrivermanifest` and `drivers\01spacecalibrator\bin\win64\driver_01spacecalibrator.dll`.
5. Start SteamVR.
6. Launch `SpaceCalibrator.exe` once. It registers `manifest.vrmanifest` with SteamVR and enables auto-start.

> [!NOTE]
> You do not need to add Space Calibrator to Steam. Running the executable directly or letting SteamVR auto-start it is sufficient.

> [!IMPORTANT]
> Releases before this layout used a `driver_01spacecalibrator` folder. If upgrading from such a release, remove that old folder from SteamVR's `drivers` directory after installing `01spacecalibrator`; keeping both can cause duplicate or conflicting driver registrations.

### Uninstalling

1. Run `SpaceCalibrator.exe -removemanifest` (or delete the installed application manifest from SteamVR's application list).
2. Delete the overlay folder, usually `%LOCALAPPDATA%\SpaceCalibrator`.
3. Delete `<SteamVR>\drivers\01spacecalibrator` and restart SteamVR.
4. Optionally delete the registry key `HKCU\Software\Classes\Local Settings\Software\OpenVR-SpaceCalibrator` to remove saved calibration profiles.

## Building from source

Requirements:
- Windows 10/11
- [CMake](https://cmake.org/download/) 3.24+
- Visual Studio 2022 (or Build Tools) with the C++ workload

```powershell
git clone --recursive https://github.com/a-popp/openvr-spacecalibrator.git
cd openvr-spacecalibrator
cmake -G "Visual Studio 17 2022" -A x64 -B bin -S .
cmake --build bin --config Release
```

Build outputs land in `bin\artifacts\<Config>` (overlay) and `bin\01spacecalibrator` (driver). `--recursive` is required because dependencies live in `lib/` as git submodules.

> [!NOTE]
> With CMake 4.x, add `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` to the configure command — the vendored minhook submodule declares compatibility with CMake < 3.5 only (this is what CI does).

## Tests

A small unit test suite covers the parts that don't need a live SteamVR session (calibration math, pose transforms, device matching, and the shared-memory protocol). It is built by default as `SpaceCalibratorTests`; pass `-DSPACECAL_BUILD_TESTS=OFF` to skip it.

```powershell
cmake --build bin --config Release --target SpaceCalibratorTests
ctest --test-dir bin -C Release --output-on-failure
```

## Development installation

After building, `install\Install-Dev.ps1` deploys the local build output to your SteamVR installation:

```powershell
# Installs both overlay and driver (auto-detects SteamVR from the registry)
.\install\Install-Dev.ps1

# Or install only one component / point at a specific SteamVR runtime
.\install\Install-Dev.ps1 -OverlayOnly
.\install\Install-Dev.ps1 -DriverOnly -SteamVRRuntime "D:\Steam\steamapps\common\SteamVR"
```

The script copies the overlay to `%LOCALAPPDATA%\SpaceCalibrator`, copies the driver into `<SteamVR>\drivers\01spacecalibrator`, and re-registers the application manifest. SteamVR must be running for manifest registration; restart SteamVR after changing the driver.

## Command-line options

`SpaceCalibrator.exe` accepts the following flags:

| Flag | Effect | Exit status |
| ---- | ------ | ----------- |
| `-installmanifest` | Registers `manifest.vrmanifest` with SteamVR and enables auto-launch, then exits | `0` on success, `-2` on OpenVR/registration failure |
| `-removemanifest` | Removes the application manifest from SteamVR, then exits | `0` if OpenVR initializes, `-2` otherwise |
| `-activatemultipledrivers` | Enables the SteamVR `activateMultipleDrivers` setting, then exits | `0` on success, `-2` otherwise |
| `-openvrpath` | Prints the SteamVR runtime path, then exits | `0` on success, `-2` otherwise |
| `-console` | Opens a console window for debug output | normal application lifecycle |

Manifest and resource paths are resolved relative to `SpaceCalibrator.exe`, so the overlay files must remain beside the executable.

## Profile storage

Calibration profiles are stored as JSON in the registry under `HKCU\Software\Classes\Local Settings\Software\OpenVR-SpaceCalibrator` (the `Config` value). This is a legacy location inherited from upstream, not a file on disk. Removing or replacing the `Config` value changes the stored calibration profile.

## Regular calibration

Use regular calibration when you do not want continuous calibration. You may need to repeat it whenever the headset and tracker playspaces drift apart.

To calibrate:

1. Start SteamVR and put on your VR headset (HMD).
2. Open the SteamVR dashboard and click the Space Calibrator icon.
3. In the Space Calibrator overlay, click `Copy Chaperone Bounds to profile`, followed by `Paste Chaperone Bounds` if you want the saved playspace geometry applied.
4. In the left `Reference Space` column, select the controller you'll calibrate with (for example, a Quest or Pico controller). In the right `Target Space` column, select your SteamVR tracker. Use `Identify selected devices` to vibrate/pulse the selected devices and confirm the selection.
5. Physically place the target tracker on top of the reference controller.
6. Keeping the two devices rigidly together, click `Start Calibration`. Move the pair around your playspace while calibration proceeds. Include varied positions and rotations for a more accurate result.
7. After calibration completes, the reference controller and target tracker should visually occupy the same space, matching their physical alignment.

## Continuous calibration

> [!NOTE]
> Continuous calibration is experimental and is inherited from Hyblocker's fork. The maintainer of this fork does not use it regularly and cannot provide detailed troubleshooting for it.

> [!IMPORTANT]
> **A tracker attached to your headset is required.**

To enable continuous calibration:

1. Start SteamVR with the VR headset you wish to use.
2. Turn on the tracker attached to the headset.
3. In Space Calibrator, select the headset as the `Reference Space` device and the headset tracker as the `Target Space` device.
4. Click `Continuous Calibration` directly. It is not necessary to start regular calibration first.
5. Move around your playspace with varied head movement and rotation while initial samples are collected.
6. Turn on your other target-space devices. They should align as continuous calibration computes and updates the target-space transform.
7. Use `Cancel Continuous Calibration` in the continuous-calibration page to stop the mode.
