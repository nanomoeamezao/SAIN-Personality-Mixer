# SAIN Personality Mixer for SPT 5

![SAIN Personality Mixer](https://raw.githubusercontent.com/Chazut/SAIN-Personality-Mixer/main/assets/branding/SAIN-Personality-Mixer-logo-preview.png)

Choose how often each SAIN personality appears on USEC and BEAR PMCs, regardless of level or equipment. This solo port of [Chazut's Mixer 1.0.0](https://github.com/Chazut/SAIN-Personality-Mixer) uses the SPT 5 IL2CPP client.

## Why use a mix?

SAIN uses level and equipment when assigning personalities. At higher levels, this can mean lots of Chads and less variety, depending on your preset.

The Mixer lets you keep a mix of aggressive, cautious and inexperienced PMCs throughout a playthrough.

## Install

Requires **SPT 5.0.0**, **EFT 48982** and the **SAIN 4.5.1 SPT 5 port** with its dependencies. Install those separately. The Mixer has no server component.

1. Close EFT. Remove any older Mixer DLL, then extract the SPT 5 ZIP into your game folder.
2. Launch SPT and open **Configuration Manager > SAIN Personality Mixer** using your configured shortcut.
3. Start a new raid to see your mix in action.

The DLL belongs in `BepInEx/plugins/SAINPersonalityMixer/`.

Existing settings in `BepInEx/config/com.chazut.sainpersonalitymixer.cfg` still apply. Enable **Log assignments** to see each mixed PMC in `BepInEx/LogOutput.log`. Fika and headless play are unverified.

## Default mix

| Personality | Chance |
|---|---:|
| Normal | 30% |
| Chad | 10% |
| Wreckless | 10% |
| Rat | 20% |
| Snapping Turtle | 10% |
| Coward | 10% |
| Timmy | 5% |
| GigaChad | 5% |

Keep the total at 100 for percentages, or let the mod balance it automatically. **Effective chances** shows the result. Zero excludes a personality. Setting all weights to zero restores SAIN's normal assignment for new bots.

## Good to know

- **PMCs only.** Scavs, bosses and other bots keep their usual SAIN assignment.
- Your SAIN preset still controls combat behavior. While mixing, the selected weights override SAIN's forced, nickname and level-based assignment rules for PMCs.
- If a preset lacks a weighted personality, the remaining choices share its weight proportionally. With no available choices, SAIN takes over.
- Each PMC gets a random roll, so one raid won't necessarily match the percentages.
- Changes apply to new bots. Existing bots keep their personality.

To uninstall, close the game and remove the `SAINPersonalityMixer` plugin folder.

## Credits and development

Chazut created [SAIN Personality Mixer](https://github.com/Chazut/SAIN-Personality-Mixer). OpenAI Codex ported it to SPT 5 and adapted the [SPT Raid Tools](https://github.com/nanomoeamezao/SPT-Raid-Tools/tree/spt5-personalities) observer for live assignment checks.

[SPT 5 changes and results](SPT5.md) · [Build and test](DEVELOPMENT.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
