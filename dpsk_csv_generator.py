#!/usr/bin/env python3
import argparse
import csv
import json
import re
import secrets
import string
from pathlib import Path

HEADER = [
    "#Username",
    "Number of devices",
    "MAC Address",
    "Passphrase",
    "VLAN ID",
    "Passphrase Expiration",
]
PASSPHRASE_ALPHABET = string.ascii_letters + string.digits
PASSPHRASE_LENGTH = 16


def generate_passphrase():
    return "".join(
        secrets.choice(PASSPHRASE_ALPHABET) for _ in range(PASSPHRASE_LENGTH)
    )


def safe_filename(ssid):
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", ssid).strip("._-")
    return f"{stem or 'network'}.csv"


def load_networks(input_path):
    with input_path.open(encoding="utf-8") as handle:
        config = json.load(handle)
    if not isinstance(config, dict) or not isinstance(config.get("networks"), list):
        raise ValueError("De JSON moet een object met een 'networks'-lijst bevatten.")
    return config["networks"]


def validate_network(network):
    if not isinstance(network, dict):
        raise ValueError("Elk netwerk moet een JSON-object zijn.")
    ssid = network.get("ssid")
    if not isinstance(ssid, str) or not ssid.strip():
        raise ValueError("Elk netwerk heeft een niet-lege 'ssid' nodig.")
    vlan = network.get("vlan")
    if isinstance(vlan, bool) or not isinstance(vlan, int) or not 1 <= vlan <= 4094:
        raise ValueError(f"Ongeldige VLAN voor '{ssid}': {vlan!r}.")
    users = network.get("users")
    if not isinstance(users, list) or not users:
        raise ValueError(f"Netwerk '{ssid}' heeft een niet-lege 'users'-lijst nodig.")


def build_rows(network):
    validate_network(network)
    ssid = network["ssid"]
    vlan = network["vlan"]
    rows = []
    used_passphrases = set()
    for user in network["users"]:
        if not isinstance(user, dict):
            raise ValueError(f"Elke gebruiker in '{ssid}' moet een JSON-object zijn.")
        username = user.get("username")
        if not isinstance(username, str) or not username.strip():
            raise ValueError(f"Elke gebruiker in '{ssid}' heeft een niet-lege 'username' nodig.")
        number_of_devices = user.get("number_of_devices", 1)
        if (
            isinstance(number_of_devices, bool)
            or not isinstance(number_of_devices, int)
            or number_of_devices < 1
        ):
            raise ValueError(f"Ongeldig aantal apparaten voor '{username}'.")
        passphrase = user.get("passphrase")
        if passphrase is None:
            passphrase = generate_passphrase()
            while passphrase in used_passphrases:
                passphrase = generate_passphrase()
        elif not isinstance(passphrase, str) or not 8 <= len(passphrase) <= 63:
            raise ValueError(
                f"Wachtwoord voor '{username}' moet 8 tot 63 tekens lang zijn."
            )
        used_passphrases.add(passphrase)
        rows.append(
            [
                username,
                number_of_devices,
                user.get("mac_address", ""),
                passphrase,
                vlan,
                user.get("passphrase_expiration", ""),
            ]
        )
    return rows


def generate_csv_files(networks, output_dir):
    if not isinstance(networks, list) or not networks:
        raise ValueError("De 'networks'-lijst mag niet leeg zijn.")
    outputs = []
    seen_paths = set()
    for network in networks:
        rows = build_rows(network)
        path = output_dir / safe_filename(network["ssid"])
        if path in seen_paths:
            raise ValueError(f"Meerdere netwerken gebruiken bestandsnaam '{path.name}'.")
        seen_paths.add(path)
        outputs.append((path, rows))
    output_dir.mkdir(parents=True, exist_ok=True)
    for path, rows in outputs:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(HEADER)
            writer.writerows(rows)
    return [path for path, _ in outputs]


def main():
    parser = argparse.ArgumentParser(
        description="Genereer per wifi-netwerk een Ruckus Unleashed DPSK-CSV."
    )
    parser.add_argument("input", type=Path, help="JSON-bestand met wifi-netwerken.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Map voor de gegenereerde CSV-bestanden. Standaard: output.",
    )
    args = parser.parse_args()
    try:
        networks = load_networks(args.input)
        paths = generate_csv_files(networks, args.output_dir)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Fout: {error}\n")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
