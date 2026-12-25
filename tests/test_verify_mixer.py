import json
import unittest

from verify_mixer import check


def bot(bot_id, role, personality, choice=None):
    excluded = personality is None
    return {
        "Id": bot_id,
        "Role": role,
        "Excluded": excluded,
        "Samples": 3,
        "Personality": personality,
        "PersonalitySamples": 0 if excluded else 3,
        "PersonalityMismatches": 0,
        "PersonalityChanges": 0,
        "MixerRolls": int(choice is not None),
        "MixerChoice": choice,
    }


def fixture(mode):
    bear, usec = ("Rat", "Rat") if mode == "rat" else ("Chad", "Normal")
    config = {"active": True, "enabled": mode != "disabled", "logging": True, "unmatchedRolls": 0,
              "weights": [0, 0, 0, 100, 0, 0, 0, 0] if mode == "rat" else [30, 10, 10, 20, 10, 10, 5, 5]}
    return [
        {"mixer": config.copy(), "world": 1, "bots": [bot(1, "pmcBEAR", bear, None if mode == "disabled" else bear),
                              bot(2, "assault", "Normal")]},
        {"mixer": config.copy(), "world": 2, "bots": [bot(1, "pmcUSEC", usec, None if mode == "disabled" else usec),
                              bot(2, "assault", None)]},
    ]


class MixerEvidenceTests(unittest.TestCase):
    def test_requires_the_requested_live_config_and_no_unmatched_rolls(self):
        for field, value in (("enabled", False), ("logging", False),
                             ("unmatchedRolls", 1), ("weights", [0, 0, 0, 100, 0, 0, 0, 0])):
            with self.subTest(field=field):
                rows = fixture("default")
                rows[1]["mixer"][field] = value
                with self.assertRaises(ValueError):
                    check(map(json.dumps, rows), "default")

    def test_requires_the_mixer_hook_even_when_disabled(self):
        rows = fixture("disabled")
        rows[0]["mixer"]["active"] = False
        with self.assertRaises(ValueError):
            check(map(json.dumps, rows), "disabled")

    def test_accepts_disabled_forced_and_default_batches(self):
        for mode in ("disabled", "rat", "default"):
            with self.subTest(mode=mode):
                reports = check(map(json.dumps, fixture(mode)), mode)
                self.assertIn("pmcBEAR=1, pmcUSEC=0", reports[0])
                self.assertIn("pmcBEAR=0, pmcUSEC=1", reports[1])
                self.assertIn("1 non-PMC SAIN controls", reports[2])

    def test_rejects_a_batch_missing_one_faction(self):
        rows = fixture("rat")
        rows[1]["bots"][0]["Role"] = "pmcBEAR"
        with self.assertRaisesRegex(ValueError, "both PMC factions"):
            check(map(json.dumps, rows), "rat")

    def test_rejects_missing_coverage(self):
        for world, slot, message in ((0, 0, "live SAIN PMC"), (0, 1, "non-PMC SAIN control")):
            with self.subTest(world=world, slot=slot):
                rows = fixture("rat")
                rows[world]["bots"].pop(slot)
                with self.assertRaisesRegex(ValueError, message):
                    check(map(json.dumps, rows), "rat")
        with self.assertRaisesRegex(ValueError, "two Mixer reports"):
            check(map(json.dumps, fixture("rat")[:1]), "rat")

    def test_rejects_invalid_assignment_evidence(self):
        cases = (
            ("rat", 0, 0, {"Personality": "Normal", "MixerChoice": "Normal"}, "expected Rat"),
            ("rat", 0, 0, {"MixerChoice": "Normal"}, "matching the live personality"),
            ("default", 0, 0, {"MixerRolls": 0, "MixerChoice": None}, "one Mixer assignment"),
            ("default", 0, 0, {"MixerRolls": 2}, "one Mixer assignment"),
            ("default", 0, 0, {"MixerRolls": True}, "incomplete personality samples"),
            ("default", 0, 0, {"PersonalityChanges": 1}, "mismatched settings"),
            ("default", 0, 0, {"PersonalityMismatches": 1}, "mismatched settings"),
            ("default", 0, 0, {"PersonalitySamples": 2}, "incomplete personality samples"),
            ("disabled", 0, 0, {"MixerRolls": 1, "MixerChoice": "Chad"}, "unexpected Mixer assignment"),
            ("default", 0, 1, {"MixerRolls": 1, "MixerChoice": "Normal"}, "unexpected Mixer assignment"),
            ("default", 1, 1, {"Personality": "Normal"}, "excluded but has a SAIN personality"),
        )
        for mode, world, slot, changes, message in cases:
            with self.subTest(mode=mode, changes=changes):
                rows = fixture(mode)
                rows[world]["bots"][slot].update(changes)
                with self.assertRaisesRegex(ValueError, message):
                    check(map(json.dumps, rows), mode)

    def test_rejects_a_probe_without_mixer_telemetry(self):
        rows = fixture("disabled")
        del rows[0]["bots"][0]["MixerChoice"]
        with self.assertRaisesRegex(KeyError, "MixerChoice"):
            check(map(json.dumps, rows), "disabled")


if __name__ == "__main__":
    unittest.main()
