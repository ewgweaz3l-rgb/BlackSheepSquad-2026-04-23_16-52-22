# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

**BlackSheepSquad** is a Unity game project (product name `BlackSheepSquad`, version `0.1.0`, company `DefaultCompany`). As of this writing it is a fresh project generated from Unity's **Universal Render Pipeline (URP) 3D template**: it contains the template's `SampleScene`, URP render/quality assets, an Input System action map, and the boilerplate tutorial Readme — but no gameplay code yet. The only C# in the repo is the template's `TutorialInfo` Readme tooling.

Treat this as a greenfield codebase: new gameplay systems, scenes, and scripts are expected to be added under `Assets/`.

## Engine & key dependencies

- **Unity Editor `6000.4.4f1`** (Unity 6) — pinned in `ProjectSettings/ProjectVersion.txt`. Use this exact version; opening with a different version will rewrite project/asset files.
- **URP `17.4.0`** (`com.unity.render-pipelines.universal`) — render pipeline. Pipeline/quality assets live in `Assets/Settings/` (`PC_RPAsset`/`PC_Renderer` and `Mobile_RPAsset`/`Mobile_Renderer` variants, plus volume profiles).
- **Input System `1.19.0`** (`com.unity.inputsystem`) — input is driven by `Assets/InputSystem_Actions.inputactions`, not the legacy `Input` API.
- **Test Framework `1.6.0`** (`com.unity.test-framework`) — UTF/NUnit for edit-mode and play-mode tests.
- Also present: AI Navigation (NavMesh), Timeline, Visual Scripting, Cinemachine-less URP template defaults. Full list in `Packages/manifest.json`.

## Repository layout

- `Assets/` — all project content (scenes, scripts, settings, input actions). New code goes here.
  - `Assets/Scenes/SampleScene.unity` — the only scene; the build's startup scene.
  - `Assets/Settings/` — URP pipeline, renderer, and volume profile assets.
  - `Assets/TutorialInfo/` — template Readme ScriptableObject + custom editor (`ReadmeEditor.cs`); safe to delete once real content exists.
- `Packages/` — package manifest and lock file; the dependency source of truth.
- `ProjectSettings/` — Unity project configuration (input, graphics, tags, physics, editor version). Edit via the Unity Editor UI, not by hand, unless making a deliberate targeted change.

`Library/`, `Temp/`, `Logs/`, `Build/`, `obj/`, and `UserSettings/` are generated and git-ignored — never commit them.

## Critical Unity conventions

- **`.meta` files are not optional.** Every asset and folder under `Assets/` has a sibling `*.meta` file that stores its GUID and import settings. When you add, move, rename, or delete an asset, the matching `.meta` must be added/moved/renamed/deleted in the same commit. References between assets are by GUID, so a missing or mismatched `.meta` breaks links silently. Prefer doing asset moves/renames inside the Unity Editor so meta files stay in sync.
- **Scenes, prefabs, and most assets are YAML.** `.gitattributes` configures `merge=unityyamlmerge` and `eol=lf` for Unity YAML, and routes binary assets (textures, audio, models, etc.) through Git LFS via the `lfs` macro. Keep large binaries in LFS; do not commit them as plain blobs.
- **MonoBehaviour ↔ scene wiring lives in YAML, not just code.** A C# script is only half of a feature; the component must be attached to a GameObject in a scene/prefab and serialized fields wired in the Editor. Changing serialized field names/types can break existing wiring.
- **Input goes through the Input System asset.** Add/modify actions in `InputSystem_Actions.inputactions` and read them via generated/`InputAction` references rather than `UnityEngine.Input`.

## Build, test, and run

There is no custom build tooling, CI, README, or linter config in the repo — workflows are the standard Unity ones.

**Run / develop:** Open the project in Unity `6000.4.4f1` and enter Play mode on `Assets/Scenes/SampleScene.unity`.

**Headless / batch (when a CLI Unity install is available):**

```bash
# Run all tests (EditMode + PlayMode) and write results
Unity -batchmode -projectPath . -runTests -testPlatform EditMode -testResults results-editmode.xml -logFile -
Unity -batchmode -projectPath . -runTests -testPlatform PlayMode -testResults results-playmode.xml -logFile -

# Produce a build (example: standalone Linux) — requires a static build method
Unity -batchmode -quit -projectPath . -buildTarget StandaloneLinux64 -executeMethod <BuildClass.BuildMethod> -logFile -
```

- Running a **single test**: pass `-testFilter "Namespace.Fixture.TestName"` (or a regex) to the `-runTests` invocation above.
- Tests live in assemblies referencing the Test Framework. There are none yet; when adding them, create a tests assembly definition (`.asmdef`) with `UNITY_INCLUDE_TESTS` and references to `UnityEngine.TestRunner`/`UnityEditor.TestRunner`. Note: there are currently **no `.asmdef` files**, so all gameplay code compiles into the default `Assembly-CSharp`; add asmdefs when introducing testable modules.
- The headless `-executeMethod` build needs a static build method in an `Editor`-folder script; none exists yet, so write one before expecting CLI builds to work.

## Git workflow notes

- Asset changes frequently touch `.meta` files and `ProjectSettings/`; review those in diffs — they are meaningful, not noise.
- LFS is configured; ensure `git lfs` is installed so binary assets resolve rather than appearing as pointer files.
