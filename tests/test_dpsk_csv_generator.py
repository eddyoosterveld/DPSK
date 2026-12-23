import csv
import tempfile
import unittest
from pathlib import Path

from dpsk_csv_generator import (
    HEADER,
    collect_entries,
    entries_to_networks,
    generate_csv_files,
    safe_filename,
)


class DpskCsvGeneratorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.output_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def read_rows(self, path):
        with path.open(encoding="utf-8", newline="") as handle:
            return list(csv.reader(handle))

    def test_generates_one_csv_per_network(self):
        networks = [
            {
                "ssid": "wifi",
                "vlan": 10,
                "users": [
                    {
                        "username": "wifi-user-1",
                        "passphrase": "TestPass123!",
                        "mac_address": "02:00:00:00:00:01",
                    }
                ],
            },
            {
                "ssid": "IOT",
                "vlan": 20,
                "users": [
                    {"username": "iot-user-1", "number_of_devices": 2}
                ],
            },
        ]

        paths = generate_csv_files(networks, self.output_dir)

        self.assertEqual([path.name for path in paths], ["wifi.csv", "IOT.csv"])
        wifi_rows = self.read_rows(self.output_dir / "wifi.csv")
        self.assertEqual(wifi_rows[0], HEADER)
        self.assertEqual(
            wifi_rows[1],
            [
                "wifi-user-1",
                "1",
                "02:00:00:00:00:01",
                "TestPass123!",
                "10",
                "",
            ],
        )
        iot_rows = self.read_rows(self.output_dir / "IOT.csv")
        self.assertEqual(iot_rows[1][0], "iot-user-1")
        self.assertEqual(iot_rows[1][1], "2")
        self.assertEqual(len(iot_rows[1][3]), 16)
        self.assertEqual(iot_rows[1][4], "20")

    def test_generated_passphrases_are_unique(self):
        networks = [
            {
                "ssid": "wifi",
                "vlan": 10,
                "users": [
                    {"username": f"user-{index}"} for index in range(5)
                ],
            }
        ]

        generate_csv_files(networks, self.output_dir)

        rows = self.read_rows(self.output_dir / "wifi.csv")
        passphrases = [row[3] for row in rows[1:]]
        self.assertEqual(len(set(passphrases)), 5)

    def test_rejects_invalid_vlan(self):
        networks = [
            {
                "ssid": "wifi",
                "vlan": 5000,
                "users": [{"username": "user-1"}],
            }
        ]

        with self.assertRaises(ValueError):
            generate_csv_files(networks, self.output_dir)

    def test_safe_filename(self):
        self.assertEqual(safe_filename("Guest WiFi/2026"), "Guest_WiFi_2026.csv")

    def test_interactive_entries_can_share_one_csv(self):
        answers = iter(["wifi", "10", "j", "wifi", "20", "n"])
        passwords = iter(["TestPass123!", "TestPass456!"])

        entries = collect_entries(
            input_func=lambda _: next(answers),
            password_func=lambda _: next(passwords),
        )
        paths = generate_csv_files(entries_to_networks(entries), self.output_dir)

        self.assertEqual([path.name for path in paths], ["wifi.csv"])
        rows = self.read_rows(self.output_dir / "wifi.csv")
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[1][0], "wifi-user-1")
        self.assertEqual(rows[1][4], "10")
        self.assertEqual(rows[2][0], "wifi-user-2")
        self.assertEqual(rows[2][4], "20")

    def test_interactive_empty_password_is_generated(self):
        answers = iter(["wifi", "10", "n"])
        passwords = iter([""])

        entries = collect_entries(
            input_func=lambda _: next(answers),
            password_func=lambda _: next(passwords),
        )

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["username"], "wifi-user-1")
        self.assertEqual(len(entries[0]["passphrase"]), 16)

    def test_missing_json_username_is_generated(self):
        networks = [
            {
                "ssid": "wifi",
                "vlan": 10,
                "users": [
                    {"passphrase": "TestPass123!"},
                    {"passphrase": "TestPass456!"},
                ],
            }
        ]

        generate_csv_files(networks, self.output_dir)

        rows = self.read_rows(self.output_dir / "wifi.csv")
        self.assertEqual(
            [row[0] for row in rows[1:]], ["wifi-user-1", "wifi-user-2"]
        )


if __name__ == "__main__":
    unittest.main()
