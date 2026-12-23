# DPSK CSV Generator

Een Python-programma om per wifi-netwerk een CSV-bestand te genereren voor het DPSK-importformaat van Ruckus Unleashed.

## CSV-formaat

```text
#Username,Number of devices,MAC Address,Passphrase,VLAN ID,Passphrase Expiration
```

## Gebruik

```bash
python3 dpsk_csv_generator.py examples/networks.json --output-dir output
```

Het programma maakt één CSV per wifi-netwerk en print de bestandsnamen. Het gebruikt alleen de Python-standaardbibliotheek.

## Invoer

Het JSON-bestand bevat een `networks`-lijst. Elk netwerk heeft een `ssid`, een `vlan` en een niet-lege `users`-lijst.

```json
{
  "networks": [
    {
      "ssid": "wifi",
      "vlan": 10,
      "users": [
        {
          "username": "wifi-user-1",
          "number_of_devices": 1
        }
      ]
    }
  ]
}
```

Per gebruiker zijn deze velden beschikbaar:

- `username`: verplicht.
- `number_of_devices`: optioneel, standaard `1`.
- `mac_address`: optioneel.
- `passphrase`: optioneel; zonder dit veld wordt een uniek wachtwoord van 16 letters en cijfers gegenereerd.
- `passphrase_expiration`: optioneel.

Controleer of gegenereerde wachtwoorden passen bij het wachtwoordformaat van het doel-WLAN in Ruckus Unleashed.

## Uitvoer

De map `output` bevat bijvoorbeeld `wifi.csv` en `IOT.csv`. Deze bestanden bevatten wachtwoorden en moeten als vertrouwelijke gegevens worden behandeld.

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
```
