import argparse
import json
import sys
from collections import Counter
from pathlib import Path


MODES = ("disabled", "rat", "default")
PMC_ROLES = ("pmcBEAR", "pmcUSEC")
MIXER_PERSONALITIES = frozenset((
    "Normal", "Chad", "Wreckless", "Rat", "SnappingTurtle", "Coward", "Timmy", "GigaChad",
))
SAIN_PERSONALITIES = MIXER_PERSONALITIES | {"Custom1", "Custom2", "Custom3", "Custom4", "Custom5"}


def check(probe, mode):
    if mode not in MODES:
        raise ValueError(f"unknown Mixer mode {mode}")
    worlds = list(map(json.loads, probe))
    if len(worlds) != 2 or any(type(row["world"]) is not int or row["world"] != index
                               for index, row in enumerate(worlds, 1)):
        raise ValueError("expected two Mixer reports for worlds 1 and 2")

    reports = []
    controls = 0
    seen_roles = set()
    expected = [0, 0, 0, 100, 0, 0, 0, 0] if mode == "rat" else [30, 10, 10, 20, 10, 10, 5, 5]
    for row in worlds:
        world = row["world"]
        mixer = row["mixer"]
        if mixer["active"] is not True:
            raise ValueError(f"world {world} has no active Mixer patch")
        if (mixer["enabled"] is not (mode != "disabled") or mixer["logging"] is not True
                or mixer["weights"] != expected or mixer["unmatchedRolls"] != 0):
            raise ValueError(f"world {world} has the wrong Mixer configuration or unmatched assignments")
        pmcs = Counter()
        for bot in row["bots"]:
            bot_id, role, excluded = bot["Id"], bot["Role"], bot["Excluded"]
            if (type(bot_id) is not int or bot_id < 1 or not isinstance(role, str)
                    or not role or type(excluded) is not bool):
                raise ValueError(f"world {world} has invalid bot metadata")
            label = f"world {world} bot {bot_id}"
            samples = bot["Samples"]
            personality = bot["Personality"]
            personality_samples = bot["PersonalitySamples"]
            mismatches = bot["PersonalityMismatches"]
            changes = bot["PersonalityChanges"]
            rolls = bot["MixerRolls"]
            choice = bot["MixerChoice"]
            if (any(type(count) is not int for count in (samples, personality_samples, mismatches, changes, rolls))
                    or samples < 2 or personality_samples != (0 if excluded else samples) or changes or mismatches):
                raise ValueError(f"{label} has incomplete personality samples or mismatched settings")
            if excluded:
                if personality is not None:
                    raise ValueError(f"{label} is excluded but has a SAIN personality")
            elif not isinstance(personality, str) or personality not in SAIN_PERSONALITIES:
                raise ValueError(f"{label} lacks a valid SAIN personality")

            is_pmc = not excluded and role in PMC_ROLES
            if is_pmc:
                pmcs[role] += 1
            elif not excluded:
                controls += 1
            if is_pmc and mode != "disabled":
                if rolls != 1 or choice != personality or personality not in MIXER_PERSONALITIES:
                    raise ValueError(f"{label} needs one Mixer assignment matching the live personality")
                if mode == "rat" and personality != "Rat":
                    raise ValueError(f"{label} expected Rat")
            elif rolls != 0 or choice is not None:
                raise ValueError(f"{label} has an unexpected Mixer assignment")

        if not pmcs:
            raise ValueError(f"world {world} needs a live SAIN PMC")
        seen_roles.update(pmcs)
        factions = ", ".join(f"{role}={pmcs[role]}" for role in PMC_ROLES)
        reports.append(f"World {world} verified Mixer {mode} with {factions}")

    if seen_roles != set(PMC_ROLES):
        raise ValueError("expected both PMC factions across the batch")
    if not controls:
        raise ValueError("expected a live non-PMC SAIN control in the batch")
    reports.append(f"Verified {controls} non-PMC SAIN controls")
    return reports


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify Mixer assignments against two SAIN raid captures.")
    parser.add_argument("capture", type=Path)
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--observer", type=Path, required=True, help="SPT Raid Tools observer directory")
    args = parser.parse_args()
    try:
        if args.capture.suffix.lower() != ".jsonl":
            raise ValueError("expected the observer's .jsonl capture")
        if not (args.observer / "verify_sain.py").is_file():
            raise ValueError(f"verify_sain.py is missing from {args.observer}")
        sys.path.insert(0, str(args.observer.resolve()))
        from verify_sain import check as check_sain

        capture = args.capture.read_bytes().splitlines()
        probe = args.capture.with_suffix(".sain").read_bytes().splitlines()
        reports = check_sain(capture, probe, personalities=True)
        reports.extend(check(probe, args.mode))
        print(*reports, sep="\n")
    except (OSError, ValueError, KeyError, TypeError, ImportError) as error:
        sys.exit(f"INCOMPLETE - {error}")
