#!/usr/bin/env python3
import argparse
import csv
import getpass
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
    network_vlan = network["vlan"]
    rows = []
    used_passphrases = set()
    for index, user in enumerate(network["users"], start=1):
        if not isinstance(user, dict):
            raise ValueError(f"Elke gebruiker in '{ssid}' moet een JSON-object zijn.")
        username = user.get("username")
        if username is None or (isinstance(username, str) and not username.strip()):
            username = f"{ssid}-user-{index}"
        elif not isinstance(username, str):
            raise ValueError(f"De gebruikersnaam voor '{ssid}' moet tekst zijn.")
        number_of_devices = user.get("number_of_devices", 1)
        if (
            isinstance(number_of_devices, bool)
            or not isinstance(number_of_devices, int)
            or number_of_devices < 1
        ):
            raise ValueError(f"Ongeldig aantal apparaten voor '{username}'.")
        user_vlan = user.get("vlan", network_vlan)
        if (
            isinstance(user_vlan, bool)
            or not isinstance(user_vlan, int)
            or not 1 <= user_vlan <= 4094
        ):
            raise ValueError(f"Ongeldige VLAN voor '{username}': {user_vlan!r}.")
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
                user_vlan,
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


def prompt_text(message, input_func):
    while True:
        value = input_func(message).strip()
        if value:
            return value
        print("Dit veld mag niet leeg zijn.")


def prompt_vlan(input_func):
    while True:
        value = input_func("VLAN [1-4094]: ").strip()
        try:
            vlan = int(value)
        except ValueError:
            vlan = None
        if vlan is not None and 1 <= vlan <= 4094:
            return vlan
        print("Voer een VLAN van 1 tot 4094 in.")


def prompt_passphrase(password_func, used_passphrases):
    while True:
        passphrase = password_func("Wachtwoord (leeg = automatisch genereren): ")
        if not passphrase:
            passphrase = generate_passphrase()
            while passphrase in used_passphrases:
                passphrase = generate_passphrase()
            return passphrase
        if not 8 <= len(passphrase) <= 63:
            print("Het wachtwoord moet 8 tot 63 tekens lang zijn.")
            continue
        if passphrase in used_passphrases:
            print("Dit wachtwoord is al gebruikt. Kies een ander wachtwoord.")
            continue
        return passphrase


def confirm(message, input_func):
    while True:
        answer = input_func(f"{message} [j/N]: ").strip().lower()
        if answer in {"", "n", "nee"}:
            return False
        if answer in {"j", "ja", "y", "yes"}:
            return True
        print("Antwoord met j of n.")


def prompt_entry(input_func, password_func, used_passphrases):
    ssid = prompt_text("Wifi-naam (SSID): ", input_func)
    vlan = prompt_vlan(input_func)
    passphrase = prompt_passphrase(password_func, used_passphrases)
    return {
        "ssid": ssid,
        "vlan": vlan,
        "passphrase": passphrase,
    }


def collect_entries(input_func=input, password_func=getpass.getpass):
    entries = []
    used_passphrases = set()
    ssid_counts = {}
    while True:
        entry = prompt_entry(input_func, password_func, used_passphrases)
        count = ssid_counts.get(entry["ssid"], 0) + 1
        ssid_counts[entry["ssid"]] = count
        entry["username"] = f"{entry['ssid']}-user-{count}"
        entries.append(entry)
        used_passphrases.add(entry["passphrase"])
        if not confirm("Wil je nog een DPSK-input aanmaken?", input_func):
            return entries


def entries_to_networks(entries):
    networks = {}
    for entry in entries:
        network = networks.setdefault(
            entry["ssid"],
            {"ssid": entry["ssid"], "vlan": entry["vlan"], "users": []},
        )
        network["users"].append(
            {
                "username": entry["username"],
                "number_of_devices": 1,
                "passphrase": entry["passphrase"],
                "vlan": entry["vlan"],
            }
        )
    return list(networks.values())


def main():
    parser = argparse.ArgumentParser(
        description="Genereer per wifi-netwerk een Ruckus Unleashed DPSK-CSV."
    )
    parser.add_argument(
        "input",
        type=Path,
        nargs="?",
        help="Optioneel JSON-bestand. Zonder dit bestand start de interactieve modus.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("output"),
        help="Map voor de gegenereerde CSV-bestanden. Standaard: output.",
    )
    args = parser.parse_args()
    try:
        if args.input is None:
            networks = entries_to_networks(collect_entries())
        else:
            networks = load_networks(args.input)
        paths = generate_csv_files(networks, args.output_dir)
    except KeyboardInterrupt:
        parser.exit(1, "\nAfgebroken.\n")
    except EOFError:
        parser.exit(1, "\nInvoer is beëindigd.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Fout: {error}\n")
    for path in paths:
        print(path)


if __name__ == "__main__":
    main()
