# Space Calibrator agent notes

<!-- BEGIN MANAGED WORKSPACE BLOCK v1 -->

## Unified workspace control plane

- This block and the `.devin` shims are generated from `E:\Developer\.devin`: change the canon there and regenerate, never the copies. This project's own instructions own its architecture and workflow.
- Never commit, print or casually read secrets, dotenv files, private keys, machine-local MCP files or token-bearing KitWright URLs.
- Get explicit approval before destructive filesystem or git operations, cloud/email/DNS mutations, purchases or publishing. Never claim verification you did not perform.

<!-- END MANAGED WORKSPACE BLOCK -->

Modern maintained Windows x64 fork of OpenVR Space Calibrator: a C++/CMake SteamVR driver plus overlay application for synchronizing tracking spaces.

## Build requirements and commands

Requirements: Windows 10/11, CMake 3.24+, Visual Studio 2022 or Build Tools with the C++ workload, and recursively initialized Git submodules under `lib/`.

```powershell
git submodule update --init --recursive
cmake -G "Visual Studio 17 2022" -A x64 -B bin -S .
cmake --build bin --config Release
```

With CMake 4.x, add `-DCMAKE_POLICY_VERSION_MINIMUM=3.5` because the vendored minhook submodule declares older CMake compatibility.

Build outputs land in `bin\artifacts\<Config>` for the overlay and `bin\01spacecalibrator` for the driver.

## Tests

```powershell
cmake --build bin --config Release --target SpaceCalibratorTests
ctest --test-dir bin -C Release --output-on-failure
```

The tests cover calibration math, pose transforms, device matching, and shared-memory protocol behavior that does not require a live SteamVR session.

## Installation safety

`install\Install-Dev.ps1` mutates the SteamVR installation by copying the driver, copying overlay files, and re-registering the application manifest. Do not run it without explicit user approval. SteamVR driver changes generally require restarting SteamVR.
