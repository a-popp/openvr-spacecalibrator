# Space Calibrator agent notes

<!-- BEGIN MANAGED WORKSPACE BLOCK v1 -->

## Unified workspace control plane

This repository is part of the `E:\Developer` unified agentic workspace. The root control plane lives in `E:\Developer\.devin`; this block and the portable `.devin/hooks/pre_tool_guard.py` copy are generated artifacts. Update the root canon and regenerate instead of hand-editing this managed block.

Precedence: this repository's `AGENTS.md` and project-specific `.devin` configuration own project architecture and workflow. The workspace layer contributes universal safety rules and routing context; it does not replace product, Unity, or upstream project instructions.

Universal safety rules:

- Never commit, print, expose, copy, or casually read real secrets, dotenv files, private keys, certificates, credential stores, machine-local MCP files, or token-bearing KitWright URLs.
- Do not perform destructive filesystem operations, git-history rewriting or force pushes, cloud/email/DNS mutations, domain purchases, real email sends, or repository publishing without explicit user approval for that action.
- Treat hooks and permission rules as guardrails, not proof of security. Use least-privilege credentials and prefer OAuth or project-scoped configuration over static broadly-scoped tokens.
- Do not claim verification that was not performed. If Unity, Blender, MCP services, tests, or external systems are unavailable, report that directly.
- Keep generated or managed files synchronized through `E:\Developer\.devin\scripts\generate_workspace_shims.py` and validate drift with `E:\Developer\.devin\scripts\validate_workspace.py`.
- External-service integrations are project opt-in and registry-driven. The authoritative catalog is `E:\Developer\.devin\workspace\integrations.json`; generated `.devin/mcp_config.json`, exact MCP permissions, `disabledTools`, and `.devin/guard-policy.json` must not be hand-edited.
- `.devin/mcp_config.json` is committable only because it must remain free of secrets and machine-local paths. `.devin/mcp_config.local.json` is ignored and may contain machine-local launch paths or credentials; never print or commit it.

External repositories under `Git Repositories/external/` are upstream-owned. Their instructions apply only inside those repositories and must not be generalized into owned projects.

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
