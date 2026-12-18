"""Tests du format line protocol : python3 -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "recepteur"))
import influx  # noqa: E402


class TestLigne(unittest.TestCase):
    def test_temperature(self):
        self.assertEqual(
            influx.ligne_depuis_csv(
                "temperatures.csv",
                {"date_utc": "2026-12-18T17:00:00+00:00", "canal": "tempf", "temperature_c": "5.5"},
            ),
            "temperature,canal=tempf temperature_c=5.5 1797613200",
        )

    def test_champs_vides_ignores(self):
        self.assertEqual(
            influx.ligne_depuis_csv(
                "sondes_etages.csv",
                {"date_utc": "2026-12-18T17:00:00+00:00", "etage": "2", "temperature_c": "18", "humidite_pct": ""},
            ),
            "etage,etage=2 temperature_c=18.0 1797613200",
        )

    def test_sonde_exterieure(self):
        self.assertEqual(
            influx.ligne_depuis_csv(
                "sondes_etages.csv",
                {"date_utc": "2026-12-18T17:00:00+00:00", "etage": "exterieur", "temperature_c": "5", "humidite_pct": "87"},
            ),
            "etage,etage=exterieur temperature_c=5.0,humidite_pct=87.0 1797613200",
        )

    def test_ligne_sans_valeur(self):
        self.assertIsNone(
            influx.ligne_depuis_csv(
                "meteo_complement.csv",
                {"date_utc": "2026-12-18T17:00:00+00:00", "co2_ppm": "", "pression_relative_hpa": ""},
            )
        )

    def test_entier_ecrit_en_flottant(self):
        self.assertIn("co2_ppm=450.0", influx.ligne("meteo", {}, {"co2_ppm": 450}, "2026-12-18T17:00:00+00:00"))

    def test_echappement(self):
        self.assertTrue(influx.ligne("m", {"canal": "a b,c"}, {"v": 1}, "2026-12-18T17:00:00+00:00").startswith("m,canal=a\\ b\\,c "))


if __name__ == "__main__":
    unittest.main()
