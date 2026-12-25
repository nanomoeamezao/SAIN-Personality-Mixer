# SPT 5 port

OpenAI Codex ported [Chazut's Mixer 1.0.0](https://github.com/Chazut/SAIN-Personality-Mixer/tree/6a17194f7f1bdb096886d8c3543e00bea3e19f91) for solo SPT 5.0.0, EFT build 48982 and the SAIN 4.5.1 IL2CPP port. The `spt5` branch keeps the original MIT license and plugin ID.

## What changed

- **Client startup.** The plugin now loads through BepInEx 6's IL2CPP `BasePlugin`. It registers the Harmony prefix in `Load`, uses the loader's log source and removes its own patch on unload or failed startup.
- **Build.** The project targets .NET 10 and references BepInEx core, generated game interop assemblies and the SAIN client pair. The build accepts an SPT root and an optional separate SAIN directory. No dependency binaries ship in the ZIP.
- **Packaging.** The archive name identifies SPT 5 and the EFT build. All shipped files live in the Mixer plugin directory so removing it also removes the bundled documentation. The packager checks the file list and the DLL hash.
- **Regression checks.** The test project resolves the generated game types, checks the real loader, SAIN and Harmony signatures, and compares bot roles with the installed game. The existing behavior suite exercises 100,000 seeded rolls, fallback paths, preset reloads and per-bot cache lifetime.

## What stayed the same

SAIN still calls `PersonalityDictionary.GetPersonality` during bot setup and when applying a new preset. The upstream selection and cache code in `Mix.cs` and `PersonalityPatch.cs` works at that point. Each eligible USEC or BEAR gets one choice. The plugin retrieves that choice's current behavior settings on subsequent calls. The eight weights, existing configuration keys, Configuration Manager controls and optional assignment logging are unchanged. No SAIN files, presets or server code need modification.

## Live verification

[SPT Raid Tools](https://github.com/nanomoeamezao/SPT-Raid-Tools/tree/4f1e6787aa2f4f7d34f105b8563dbefd652e1dd6) supplies Raid Driver, Raid Observer and the base capture verifiers. Raid Driver runs two daytime Factory raids per launch. The optional [Mixer probe](https://github.com/nanomoeamezao/SPT-Raid-Tools/blob/4f1e6787aa2f4f7d34f105b8563dbefd652e1dd6/observer/MixerProbe.cs) joins logged assignments to live bots in memory. The SAIN observer checks the personality and preset settings after initialization. The [Mixer verifier](https://github.com/nanomoeamezao/SAIN-Personality-Mixer/blob/spt5/tests/verify_mixer.py) checks the active configuration, both PMC factions, a non-PMC control, and one assignment per eligible PMC when enabled. The framework checks the roster and cleanup across both raids.

See [DEVELOPMENT.md](DEVELOPMENT.md) for reproduction steps. The test framework is a separate development dependency. Players need only the Mixer plugin and its normal SAIN dependencies.

## Test conditions

The offline suite checked behavior with fixed random inputs and resolved the compiled DLL against the game and SAIN assemblies. Builds against the staged and installed SAIN binaries produced identical Mixer DLLs.

Each completed trial used a fresh software-rendered client and a disposable solo profile. The launcher used the separate Raid Tools navigation build's `-Invisible` option with the resize fix described below. The driver confirmed that the game ran on a separate desktop without input. Settings stayed fixed for each pair of raids. The observer sampled live bots repeatedly and recorded the Mixer configuration at raid teardown.

An initial control run timed out at the menu after EFT resized its window. Raid Driver now clears the outstanding resize request when the requested size is reached. The repeat run restored the window after the first raid and entered the second. The incomplete run is excluded from the results.

## Results

The offline suite passed 1,124 regression and binary checks and seven Mixer verifier tests. The following eight solo raids completed in invisible mode.

| Trial (two raids each) | USEC | BEAR | Other bots | Mixer assignments | Personality samples |
|---|---:|---:|---:|---:|---:|
| Disabled | 5 | 7 | 5 | 0 | 187 |
| Rat at 100% | 5 | 6 | 4 | 11 | 165 |
| Defaults | 5 | 6 | 6 | 11 | 194 |
| Defaults repeated | 6 | 7 | 6 | 13 | 219 |
| Total | 21 | 26 | 21 | 35 | 765 |

All 35 PMCs with Mixer enabled received exactly one assignment matching their live SAIN personality. All 11 forced choices were Rat. Mixer left the 12 disabled PMCs and all 21 other bots alone. No sampled bot changed personality or used settings that disagreed with the active preset.

Snapping Turtle appeared on 7 of 11 PMCs in the first default trial and 2 of 13 in the repeat. These small samples check the assignment path but cannot establish long-run percentages. The seeded regression covers weight selection separately.

Manual Configuration Manager interaction, live preset reloads, hardware rendering, long raids and Fika remain unverified.
