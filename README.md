# DPSK CSV Generator

Een Python-programma om per wifi-netwerk een CSV-bestand te genereren voor het DPSK-importformaat van Ruckus Unleashed.

## CSV-formaat

```text
#Username,Number of devices,MAC Address,Passphrase,VLAN ID,Passphrase Expiration
```

## Interactief gebruik

```bash
python3 dpsk_csv_generator.py --output-dir output
```

Op Windows kun je `py` in plaats van `python3` gebruiken.

Het script vraagt om een wifi-naam, VLAN en wachtwoord. Je typt geen gebruikersnaam; het programma maakt automatisch namen zoals `Gast-user-1` aan.

Na elke input vraag het script: `Wil je nog een DPSK-input aanmaken?`.

- Bij dezelfde SSID wordt een extra regel aan dezelfde CSV toegevoegd.
- Bij een andere SSID wordt een eigen CSV gemaakt.
- Elke regel koppelt een wachtwoord aan een VLAN ID via DPSK.
- Leeg laten bij het wachtwoord genereert automatisch een uniek wachtwoord van 16 letters en cijfers.
- Wachtwoordinvoer wordt niet zichtbaar tijdens het typen.

Of VLAN-toewijzing via DPSK wordt ondersteund, hangt af van je Unleashed-firmwareversie. Test dit eerst met één wachtwoord voordat je meerdere regels importeert.

## Optioneel: JSON-invoer

```bash
python3 dpsk_csv_generator.py examples/networks.json --output-dir output
```

Het JSON-bestand bevat een `networks`-lijst. Elk netwerk heeft een `ssid`, een `vlan` en een niet-lege `users`-lijst.

```json
{
  "networks": [
    {
      "ssid": "wifi",
      "vlan": 10,
      "users": [
        {
          "number_of_devices": 1
        }
      ]
    }
  ]
}
```

Per gebruiker zijn deze velden beschikbaar:

- `username`: optioneel; wanneer weggelaten wordt een naam zoals `wifi-user-1` automatisch gemaakt.
- `number_of_devices`: optioneel, standaard `1`.
- `vlan`: optioneel; overschrijft het VLAN van het netwerk voor deze gebruiker.
- `mac_address`: optioneel.
- `passphrase`: optioneel; zonder dit veld wordt een uniek wachtwoord gegenereerd.
- `passphrase_expiration`: optioneel.

Controleer of gegenereerde wachtwoorden passen bij het wachtwoordformaat van het doel-WLAN in Ruckus Unleashed.

## Uitvoer

De map `output` bevat bijvoorbeeld `wifi.csv` en `IOT.csv`. Deze bestanden bevatten wachtwoorden en moeten als vertrouwelijke gegevens worden behandeld.

## Tests

```bash
python3 -m unittest discover -s tests -t . -v
```
