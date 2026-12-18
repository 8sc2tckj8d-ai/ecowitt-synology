"""Tests des CSV mensuels et de l'archivage : python3 -m unittest discover -s tests"""
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "recepteur"))
import stockage  # noqa: E402

ENTETE = "date_utc;canal;temperature_c\r\n"


class TestStockage(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_mois_utc(self):
        # 31/12 23:30 UTC = 1er janvier a Paris : reste en decembre (UTC)
        self.assertEqual(stockage.mois_de("2026-12-31T23:30:00+00:00"), "2026-12")
        self.assertEqual(stockage.mois_de("2027-01-01T00:30:00+01:00"), "2026-12")

    def test_migration(self):
        ancien = self.dossier / "temperatures.csv"
        ancien.write_text(
            ENTETE
            + "2026-11-30T23:59:00+00:00;tempf;1.0\r\n"
            + "2026-12-01T00:00:00+00:00;tempf;2.0\r\n"
            + "2026-12-02T00:00:00+00:00;tempf;3.0\r\n",
            encoding="utf-8",
        )
        messages = stockage.migrer_anciens(self.dossier)
        self.assertEqual(len(messages), 1)
        self.assertFalse(ancien.exists())
        self.assertTrue((self.dossier / "migration" / "temperatures.csv").exists())
        nov = stockage.chemin_mensuel(self.dossier, "temperatures", "2026-11").read_bytes().decode()
        dec = stockage.chemin_mensuel(self.dossier, "temperatures", "2026-12").read_bytes().decode()
        self.assertEqual(nov, ENTETE + "2026-11-30T23:59:00+00:00;tempf;1.0\r\n")
        self.assertTrue(dec.startswith(ENTETE))
        self.assertEqual(dec.count("\r\n"), 3)
        self.assertEqual(stockage.migrer_anciens(self.dossier), [])

    def test_archivage(self):
        nov = stockage.chemin_mensuel(self.dossier, "temperatures", "2026-11")
        dec = stockage.chemin_mensuel(self.dossier, "temperatures", "2026-12")
        nov.parent.mkdir()
        nov.write_text(ENTETE + "2026-11-30T23:59:00+00:00;tempf;1.0\r\n")
        dec.write_text(ENTETE + "2026-12-01T00:00:00+00:00;tempf;2.0\r\n")
        contenu_nov = nov.read_bytes()

        messages = stockage.archiver_mois_passes(self.dossier, "2026-12")
        self.assertEqual(len(messages), 1)
        self.assertFalse(nov.exists())
        self.assertTrue(dec.exists())
        with zipfile.ZipFile(self.dossier / "archives" / "2026-11.zip") as archive:
            self.assertEqual(archive.read("temperatures_2026-11.csv"), contenu_nov)
        self.assertEqual(list((self.dossier / "archives").glob("*.tmp")), [])

        # Nouvel essai : rien a faire ; un reliquat ne doit pas ecraser l'archive
        self.assertEqual(stockage.archiver_mois_passes(self.dossier, "2026-12"), [])
        nov.write_text(ENTETE + "2026-11-30T23:59:30+00:00;tempf;1.5\r\n")
        stockage.archiver_mois_passes(self.dossier, "2026-12")
        self.assertTrue((self.dossier / "archives" / "2026-11-2.zip").exists())

    def test_sources_import(self):
        (self.dossier / "temperatures.csv").write_text(ENTETE + "2026-10-01T00:00:00+00:00;tempf;0.5\r\n")
        dec = stockage.chemin_mensuel(self.dossier, "temperatures", "2026-12")
        dec.parent.mkdir()
        dec.write_text(ENTETE + "2026-12-01T00:00:00+00:00;tempf;2.0\r\n")
        nov = stockage.chemin_mensuel(self.dossier, "temperatures", "2026-11")
        nov.write_text(ENTETE + "2026-11-30T23:59:00+00:00;tempf;1.0\r\n")
        stockage.archiver_mois_passes(self.dossier, "2026-12")
        (self.dossier / "migration").mkdir()
        (self.dossier / "migration" / "temperatures.csv").write_text(ENTETE + "ignore;tempf;9\r\n")

        vus = []
        for schema, source, ouvrir in stockage.sources_csv(self.dossier):
            with ouvrir() as flux:
                vus.append((schema, source, flux.read().splitlines()[1]))
        self.assertEqual(
            vus,
            [
                ("temperatures.csv", "temperatures.csv", "2026-10-01T00:00:00+00:00;tempf;0.5"),
                ("temperatures.csv", "mensuel/temperatures_2026-12.csv", "2026-12-01T00:00:00+00:00;tempf;2.0"),
                ("temperatures.csv", "archives/2026-11.zip:temperatures_2026-11.csv",
                 "2026-11-30T23:59:00+00:00;tempf;1.0"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
