"""Integrity tests for Grand Line Draft 5.0 bundle."""
from __future__ import annotations
import json
import gzip
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


class CharacterDataIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.characters = json.loads((BASE / "characters.json").read_text(encoding="utf-8"))
        cls.data = json.loads((BASE / "character_ratings.json").read_text(encoding="utf-8"))
        with gzip.open(BASE / "matchup_results.json.gz", "rt", encoding="utf-8") as handle:
            cls.matchups = json.load(handle)
        cls.ratings = cls.data["characters"]

    def test_character_ids_and_names_are_unique(self):
        self.assertEqual(len(self.characters), 140)
        self.assertEqual(len({c["id"] for c in self.characters}), len(self.characters))
        self.assertEqual(len({c["name"] for c in self.characters}), len(self.characters))
        self.assertEqual(len(self.ratings), 140)
        self.assertEqual(set(c["name"] for c in self.characters), set(self.ratings))

    def test_every_character_has_fivefold_values_and_rationales(self):
        expected = {"devil_fruit", "haki", "strength", "speed", "battle_iq"}
        for character in self.characters:
            profile = self.ratings[character["name"]]
            ranking = profile["ranking_stats"]
            self.assertTrue(expected.issubset(ranking), character["name"])
            for key in expected - {"haki"}:
                value = ranking[key]
                self.assertIsInstance(value, (int, float), f"{character['name']} / {key}")
                self.assertGreaterEqual(value, 0, f"{character['name']} / {key}")
                self.assertLessEqual(value, 100, f"{character['name']} / {key}")
                self.assertTrue(ranking.get("rationale", {}).get(key), f"Missing rationale: {character['name']} / {key}")
            haki = ranking["haki"]
            self.assertTrue(haki is None or (isinstance(haki, (int, float)) and 0 <= haki <= 100), character["name"])
            self.assertTrue(ranking.get("rationale", {}).get("haki"), f"Missing Haki rationale: {character['name']}")

    def test_whitebeard_has_confirmed_quake_fruit(self):
        profile = self.ratings["Edward Newgate"]
        self.assertEqual(profile["ranking_stats"]["devil_fruit"], 100)
        self.assertIn("Gura Gura no Mi", profile["devil_fruit_name"])
        self.assertEqual(profile["devil_fruit_status"], "bestätigt")

    def test_well_known_fruit_users_are_not_zeroed(self):
        known_users = [
            "Monkey D. Luffy", "Tony Tony Chopper", "Nico Robin", "Brook", "Portgas D. Ace",
            "Sabo", "Edward Newgate", "Marshall D. Teach", "Buggy", "Crocodile",
            "Donquixote Doflamingo", "Boa Hancock", "Bartholomew Kuma", "Perona",
            "Bentham (Bon Clay)", "Enel", "Caesar Clown", "Charlotte Linlin",
            "Charlotte Katakuri", "Charlotte Cracker", "Charlotte Perospero", "Kaido",
            "X Drake", "Jewelry Bonney", "Capone Bege", "Bartolomeo", "Kozuki Momonosuke",
            "Marco", "Bellamy", "Rob Lucci", "Kaku", "Magellan", "Smoker", "Sengoku",
            "Sakazuki (Akainu)", "Kuzan (Aokiji)", "Borsalino (Kizaru)", "Issho (Fujitora)",
            "Aramaki (Ryokugyu)", "Emporio Ivankov", "Dr. Vegapunk", "Shiryu", "Van Augur",
            "Jesus Burgess", "Donquixote Rosinante", "Charlotte Pudding", "Blueno", "Shiki",
            "Charlotte Smoothie", "Charlotte Oven", "Charlotte Daifuku", "Jozu", "S-Hawk",
            "S-Snake", "S-Bear", "S-Shark", "Shepherd Sommers", "Rimoshifu Killingham",
        ]
        for name in known_users:
            self.assertGreater(self.ratings[name]["ranking_stats"]["devil_fruit"], 0, name)

    def test_unknown_haki_is_not_falsely_quantified(self):
        unknown = [n for n, p in self.ratings.items() if p.get("haki_score") is None]
        self.assertGreater(len(unknown), 0)
        for name in unknown:
            profile = self.ratings[name]
            self.assertIsNone(profile.get("haki_score"), name)
            self.assertTrue(any(token in str(profile.get("haki_status", "")).lower() for token in ("unbekannt", "nicht bestätigt")), name)
            self.assertIsNone(profile["ranking_stats"]["haki"], name)

    def test_user_power_anchors(self):
        expected = {
            "Imu":100, "Joy Boy":100, "Rocks D. Xebec":99,
            "Gol D. Roger":98, "Edward Newgate":98, "Monkey D. Garp":98,
            "Shanks":97, "Dracule Mihawk":97, "Kaido":96, "Monkey D. Luffy":96,
            "Charlotte Katakuri":89, "Queen":86, "Donquixote Doflamingo":83, "Gecko Moria (Prime)":89, "Kyros":78, "Ashura Doji":82, "Vergo":79, "Kanjuro":77,
            "Kozuki Oden":94, "Borsalino (Kizaru)":93, "Marco":90, "Charlotte Cracker":84, "Charlotte Smoothie":85, "Eustass Kid":88, "Boa Hancock":87, "Koby":84,
        }
        for name, power in expected.items():
            self.assertEqual(self.ratings[name]["power"], power, name)

    def test_matchup_matrix_complete_and_simulated(self):
        matchups = self.matchups
        self.assertEqual(len(matchups), 140 * 139 // 2)
        self.assertEqual(len({tuple(sorted((m["a"], m["b"]))) for m in matchups}), len(matchups))
        for item in matchups:
            self.assertEqual(item["simulations_per_pair"], 15000)
            self.assertEqual(item["a_wins_simulated"] + item["b_wins_simulated"], 15000)
            self.assertAlmostEqual(item["a_win_probability"] + (100-item["a_win_probability"]), 100.0)
            self.assertTrue(item.get("reason"))

    def test_disputed_matchup_directions_are_consistent(self):
        index = {tuple(sorted((m["a"],m["b"]))):m for m in self.matchups}
        def chance(a,b):
            row=index[tuple(sorted((a,b)))]
            return row["a_win_probability"] if row["a"]==a else 100-row["a_win_probability"]
        self.assertTrue(48 <= chance("Shanks","Dracule Mihawk") <= 54)
        self.assertGreater(chance("Kaido","Monkey D. Luffy"),50)
        self.assertGreater(chance("Queen","Donquixote Doflamingo"),50)
        self.assertGreater(chance("Queen","Charlotte Cracker"),50)
        self.assertGreater(chance("Charlotte Katakuri","Boa Hancock"),50)

    def test_new_15_character_profiles_are_present(self):
        expected = {"Charlotte Smoothie","Charlotte Oven","Charlotte Daifuku","Charlotte Snack","Urouge","Edward Weevil","Vista","Jozu","S-Hawk","S-Snake","S-Bear","S-Shark","Limejuice","Shepherd Sommers","Rimoshifu Killingham"}
        actual={c["name"] for c in self.characters}
        self.assertTrue(expected.issubset(actual))
        ids=[c["id"] for c in self.characters]
        self.assertEqual(len(ids),len(set(ids)))

    def test_manga_cutoff_and_simulation_count(self):
        method=self.data["matchup_method"]
        self.assertEqual(method["simulations_per_pair"],15000)
        self.assertEqual(method["unique_pairs"],9730)
        self.assertEqual(method["total_simulated_fights"],145950000)
        self.assertEqual(self.data["review_summary"]["date"],"2026-12-18")
        self.assertIn("1201", self.data["anime_cutoff"])
        self.assertEqual(self.data["weights"], {"power":0.62,"haki":0.20,"abilities":0.14,"versatility":0.04})
        self.assertEqual(self.data["matchup_method"]["duel_weights"]["haki"], 0.16)
        self.assertEqual(self.data["matchup_method"]["duel_weights"]["power"], 0.49)

    def test_katakuri_haki_recalibration(self):
        kat=self.data["characters"]["Charlotte Katakuri"]
        self.assertEqual(kat["haki_score"],89)
        self.assertEqual(kat["ranking_stats"]["haki"],89)
        self.assertEqual(kat["haki_breakdown"]["observation"]["score"],98)
        self.assertEqual(kat["haki_breakdown"]["armament"]["score"],89)
        self.assertEqual(kat["haki_breakdown"]["conqueror"]["score"],80)
        self.assertEqual(kat["power"],89)
        self.assertEqual(len([m for m in self.matchups if "Charlotte Katakuri" in (m["a"],m["b"])]),139)


    def test_new_five_profiles_luffy_nusjuro_and_prime_moria(self):
        names = {c["name"] for c in self.characters}
        self.assertTrue({"Kyros", "Ashura Doji", "Gecko Moria (Prime)", "Vergo", "Kanjuro"}.issubset(names))
        self.assertEqual(self.ratings["Monkey D. Luffy"]["power"], 96)
        nus = self.ratings["Ethanbaron V. Nusjuro"]
        self.assertEqual(nus["haki_score"], 93)
        self.assertEqual(set(nus["haki_types"]), {"Observationshaki", "Rüstungshaki", "Königshaki"})
        moria = self.ratings["Gecko Moria (Prime)"]
        self.assertEqual(moria["power"], 89)
        self.assertEqual(moria["confidence"], "Niedrig")
        self.assertIn("nicht vollständig dargestellt", moria["rationale"])

    def test_v6_1_user_requested_haki_anchors_and_consistency(self):
        luffy=self.ratings["Monkey D. Luffy"]
        bigmom=self.ratings["Charlotte Linlin"]
        self.assertEqual(luffy["haki_score"],97)
        self.assertEqual(luffy["haki_display"],97)
        self.assertEqual(luffy["ranking_stats"]["haki"],97)
        self.assertEqual(bigmom["haki_score"],95)
        self.assertEqual(bigmom["haki_display"],95)
        self.assertGreater(luffy["haki_score"],bigmom["haki_score"])
        self.assertEqual(self.ratings["Koby"]["haki_score"],89)
        self.assertEqual(self.ratings["Ashura Doji"]["haki_score"],85)
        self.assertEqual(self.ratings["Donquixote Doflamingo"]["haki_score"],85)
        sanji=self.ratings["Sanji"]
        self.assertNotIn("Königshaki", " ".join(sanji["haki_types"]))
        self.assertIsNone(sanji["haki_breakdown"]["conqueror"]["score"])
        for name,p in self.ratings.items():
            value=p.get("haki_score")
            if value is None:
                self.assertEqual(p.get("haki_display"),"–",name)
                self.assertIsNone(p["ranking_stats"].get("haki"),name)
            else:
                self.assertEqual(p.get("haki_display"),value,name)
                self.assertEqual(p["ranking_stats"].get("haki"),value,name)
                self.assertEqual(p["combat_stats"].get("haki_mastery"),value,name)

    def test_v6_2_power_weight_and_matrix_rebuild_metadata(self):
        self.assertEqual(self.data["weights"], {"power":0.62,"haki":0.20,"abilities":0.14,"versatility":0.04})
        self.assertEqual(self.data["matchup_method"]["version"],"v6.3.0-one-piece-character-rebalance")
        self.assertEqual(len(self.matchups),9730)
        self.assertTrue(all("calibration_offset" in row for row in self.matchups))
        self.assertTrue(all("chapter 1201" in row["evidence_cutoff"].lower() for row in self.matchups))
        self.assertEqual(self.ratings["Kozuki Oden"]["power"],94)
        self.assertEqual(self.ratings["Borsalino (Kizaru)"]["power"],93)
        self.assertEqual(self.ratings["Marco"]["power"],90)
        self.assertEqual(self.ratings["Ashura Doji"]["power"],82)
        self.assertEqual(self.ratings["Charlotte Cracker"]["power"],84)
        self.assertEqual(self.ratings["Charlotte Smoothie"]["power"],85)
        self.assertEqual(self.ratings["Queen"]["power"],86)
        self.assertEqual(self.ratings["Eustass Kid"]["power"],88)
        self.assertEqual(self.ratings["Boa Hancock"]["power"],87)
        self.assertEqual(self.ratings["Koby"]["power"],84)

    def test_v6_3_user_power_and_haki_updates(self):
        expected = {
            "Pedro":76, "Brook":85, "Charlotte Snack":80, "Kanjuro":77,
            "Killer":80, "Don Chinjao":81, "Charlotte Perospero":81,
            "Rimoshifu Killingham":90, "X Drake":79, "Shepherd Ju Peter":91,
            "Usopp":64, "Caesar Clown":70, "Cavendish":74, "Sentomaru":77,
            "Franky":76, "Emporio Ivankov":80, "Nami":64, "Shepherd Sommers":90,
        }
        for name, value in expected.items():
            self.assertEqual(self.ratings[name]["power"], value, name)
            self.assertTrue(self.ratings[name]["v6_3_individual_review"]["reviewed"], name)
        self.assertEqual(self.ratings["Brook"]["abilities"],95)
        self.assertEqual(self.ratings["Nami"]["power"],self.ratings["Usopp"]["power"])
        doffy=self.ratings["Donquixote Doflamingo"]
        self.assertEqual(doffy["power"],83)
        self.assertEqual(doffy["haki_score"],85)
        self.assertEqual(doffy["haki_display"],85)
        self.assertEqual(doffy["ranking_stats"]["haki"],85)
        killingham=self.ratings["Rimoshifu Killingham"]
        self.assertIn("Observationshaki",killingham["haki_types"])
        self.assertIsNone(killingham["haki_score"])
        peter=self.ratings["Shepherd Ju Peter"]
        self.assertIn("Observationshaki",peter["haki_types"])
        self.assertIsNone(peter["haki_score"])
        self.assertIn("Spoiler",self.data["spoiler_cutoff"])
        self.assertEqual(self.data["schema_version"],"6.3.0")

    def test_v6_2_power_level_rebalance_and_audit(self):
        expected = {
            "Scopper Gaban": 94, "Benn Beckman": 92, "Marco": 90, "Jaygarcia Saturn": 93,
            "Figarland Shamrock": 91, "King": 89, "Rob Lucci": 88, "Figarland Garling": 90,
            "Shepherd Ju Peter": 88, "Lucky Roux": 87, "Yasopp": 86, "Crocodile": 86,
            "Shiryu": 86, "Magellan": 87, "Portgas D. Ace": 85, "Jack": 82, "Vergo": 79,
            "Kaku": 82, "Charlotte Perospero": 82, "Van Augur": 84, "Jesus Burgess": 81,
            "Brook": 77, "Emporio Ivankov": 76, "Smoker": 76, "Kozuki Momonosuke": 70,
        }
        self.assertEqual(self.data["schema_version"], "6.3.0")
        self.assertEqual(self.data["review_summary"]["updated_character_count_v6_2"], len(expected))
        self.assertEqual(self.data["review_summary"]["characters_individually_reviewed"], 140)
        for name, value in expected.items():
            profile = self.ratings[name]
            self.assertTrue(profile["v6_2_individual_review"]["reviewed"], name)
            self.assertEqual(profile["v6_2_individual_review"]["power_new"], value, name)
        self.assertEqual(self.ratings["King"]["power"], self.ratings["Charlotte Katakuri"]["power"])
        self.assertEqual(self.ratings["Charlotte Katakuri"]["haki_score"], 89)
        self.assertEqual(self.ratings["Vergo"]["haki_score"], 85)


if __name__ == "__main__":
    unittest.main()

class CurrentReleaseModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        sys.path.insert(0, str(BASE))
        import generate_power_matrix as generator
        cls.generator = generator
        cls.data = json.loads((BASE / "character_ratings.json").read_text(encoding="utf-8"))
        cls.ratings = cls.data["characters"]
        with gzip.open(BASE / "matchup_results.json.gz", "rt", encoding="utf-8") as handle:
            cls.matchups = json.load(handle)

    def test_requested_team_and_duel_weights(self):
        self.assertEqual(self.data["weights"], {"power": .62, "haki": .20, "abilities": .14, "versatility": .04})
        self.assertEqual(self.data["matchup_method"]["duel_weights"], self.generator.WEIGHTS)
        self.assertAlmostEqual(sum(self.data["weights"].values()), 1.0)
        self.assertAlmostEqual(sum(self.generator.WEIGHTS.values()), 1.0)

    def test_matrix_base_gaps_match_current_duel_formula(self):
        scores = {name: self.generator.duel_rating(profile) for name, profile in self.ratings.items()}
        for row in self.matchups:
            self.assertAlmostEqual(row["base_score_gap"], round(scores[row["a"]] - scores[row["b"]], 6), places=6)
            self.assertEqual(row["evidence_cutoff"], "One Piece manga chapter 1201 · 07.12.2026")

    def test_requested_power_and_haki_changes(self):
        expected = {
            "Kozuki Oden": 94, "Borsalino (Kizaru)": 93, "Marco": 90,
            "Ashura Doji": 82, "Charlotte Cracker": 84, "Charlotte Smoothie": 85,
            "Queen": 86, "Eustass Kid": 88, "Boa Hancock": 87, "Koby": 84,
        }
        for name, score in expected.items():
            self.assertEqual(self.ratings[name]["power"], score, name)
        self.assertEqual(self.ratings["Charlotte Linlin"]["haki_score"], 95)
        self.assertEqual(self.ratings["Monkey D. Luffy"]["haki_score"], 97)
        self.assertEqual(self.ratings["Koby"]["haki_score"], 89)
        self.assertIsNone(self.ratings["Sanji"]["haki_breakdown"]["conqueror"]["score"])

    def test_app_fallback_uses_new_one_piece_weights_and_preserves_naruto(self):
        source = (BASE / "app.py").read_text(encoding="utf-8")
        self.assertIn('"power": 0.49, "haki": 0.16, "abilities": 0.12', source)
        self.assertIn('"power": 0.55, "haki": 0.10, "abilities": 0.12', source)

    def test_latest_cutoff_metadata(self):
        self.assertEqual(self.data["anime_cutoff"], "One Piece Manga Kapitel 1201 · 07.12.2026")
        self.assertEqual(self.data["review_summary"]["cutoff_chapter"], 1201)
        self.assertIn("1201", self.data["sources"]["official_latest_chapter"])
