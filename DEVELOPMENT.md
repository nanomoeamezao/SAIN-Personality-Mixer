# Build and validate

Use PowerShell 7, .NET 10 SDK, Python 3.11+ and a prepared SPT 5.0.0 installation with EFT 48982. The plugin references BepInEx 6 and the generated IL2CPP assemblies under `BepInEx/interop`. The client and shared SAIN 4.5.1 assemblies must come from the same SPT 5 build.

```powershell
$game = (Resolve-Path -LiteralPath (Read-Host 'Path to your SPT 5 installation')).Path
$sain = Join-Path $game 'BepInEx\plugins\SAIN'
dotnet build SAINPersonalityMixer.csproj -c Release "-p:SptRoot=$game" "-p:SainDirectory=$sain"
$dll = 'bin\Release\net10.0\SAINPersonalityMixer.dll'
dotnet run --project tests/Regression -c Release "-p:SptRoot=$game" "-p:SainDirectory=$sain" -- $dll $sain $game
python -B -m unittest discover -s tests
pwsh -NoProfile -File scripts/Package.ps1 -SptRoot $game -SainDirectory $sain
```

You can set the `SptRoot` environment variable instead of passing the MSBuild property. Change `$sain` to build against staged SAIN binaries. Building leaves the game untouched.

Run `./scripts/Package.ps1` to build and create the installation ZIP in `dist/`. It accepts the same installation paths as PowerShell parameters (`-SptRoot` and `-SainDirectory`). Use `-SkipBuild` to package an existing Release build.

## Validation

The regression harness exercises the production mix and patch adapter using the real shared settings types and stand-ins for live bots. It covers 100,000 seeded rolls, PMC filtering, preset changes, fallbacks and cache lifetime. The three arguments after `--` add binary compatibility checks against the release DLL and installed references.

## Optional live checks with SPT Raid Tools

Use a disposable game installation with the SAIN Default preset. Follow the [SPT Raid Tools instructions](https://github.com/nanomoeamezao/SPT-Raid-Tools/tree/spt5-personalities) for its disposable profile, local server and background launch requirements. Unlock daytime Factory. Early exits can cost gear and health. Keep raw logs private.

From the Mixer repository root, build the optional Mixer probe in a separate checkout. It subscribes to assignment logs in memory and compares the choices with live bots and the active preset. It never requests another assignment.

```powershell
$tools = 'work/raid-tools'
git clone --branch spt5-personalities https://github.com/nanomoeamezao/SPT-Raid-Tools.git $tools
git -C $tools checkout --detach 4f1e6787aa2f4f7d34f105b8563dbefd652e1dd6
pwsh -NoProfile -File "$tools/build.ps1" -GameDir $game -MixerProbe
```

Install Mixer, the Mixer build of Raid Observer and matching Raid Driver into the disposable game. Start its server. Use a fresh client per mode. Keep **Log assignments** enabled and leave the weights fixed for both raids. The observer records the configuration at teardown.

| Mode | Enabled | Weights |
|---|---|---|
| disabled | false | Defaults |
| rat | true | Rat 100, all others 0 |
| default | true | Defaults |

The pinned driver uses `-Desktop2`, which can briefly take focus. The [recorded trials](SPT5.md) used the same observer with an invisible-mode driver from separate Raid Tools navigation work. With a matching driver and launcher that support invisible mode, replace `-Desktop2` with `-Invisible`.

```powershell
pwsh -NoProfile -File "$tools/driver/run.ps1" -GameDir $game -StartClient -LowGraphics -Desktop2 -Warp -Factory -CloseClient
if ($LASTEXITCODE) { throw 'Factory run incomplete' }
$capture = Get-ChildItem "$game\BepInEx\RaidObserver" -Filter '*.jsonl' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
python -B tests/verify_mixer.py $capture.FullName --mode rat --observer "$tools/observer"
```

Replace `rat` with the mode used for the run. The verifier needs both the JSONL and its matching `.sain` file. It requires both PMC factions across the pair, a live non-PMC control, matching weights and a registered Mixer patch even when disabled. Remove temporary plugins and configuration when done.

## Integration notes

- Only `pmcUSEC` and `pmcBEAR` roles use the mix.
- The mixer bypasses SAIN's level, equipment, nickname and forced-personality assignment rules, including assignment enable/chance settings. Behavior settings still come from the active SAIN preset.
- Preset reloads refresh behavior settings while preserving each bot's selected personality.
- Missing personalities are excluded and the remaining choices are reweighted, with a warning. If a cached personality disappears after a preset reload, SAIN handles that bot's assignment until it becomes available again.
- Other mods patching the same assignment method can affect the result. Multiplayer is outside this port's validation.
- Assignment happens when SAIN configures bots. There is no per-frame scan, and no SAIN files or presets are replaced.

SAIN is a separate required download maintained by its respective authors. Its assemblies and the game's assemblies are not bundled.
