# Medical Image Viewer - Lääketieteellisten Kuvien Vertailusovellus

Django-pohjainen web-sovellus lääketieteellisten kuvien (MRI, CT, röntgen, ym.) rinnakkaiseen vertailuun. Sovellus mahdollistaa kahden kuvasarjan samanaikaisen tarkastelun ikkunointi- ja selausominaisuuksilla.

## Ominaisuudet

- **Rinnakkainen kuvanäyttö**: Kaksi kuvaikkunaa vertailua varten
- **Kuvaselaus**: Helppo navigointi kuvasarjojen läpi
- **Ikkunointi/Level**: Säädettävät window center ja window width -asetukset
- **DICOM-tuki**: Tuki sekä DICOM- että tavallisille kuvatiedostoille
- **Lääketieteellinen käyttöliittymä**: Musta tausta optimaalista kuvan tarkastelua varten
- **Responsiivinen käyttöliittymä**: Toimii eri kokoisilla näytöillä
- **Näppäinkomennot**: Nopea navigointi näppäimistöllä

## Asennusohje

### 1. Riippuvuudet

Projekti käyttää Python virtuaaliympäristöä, joka on jo konfiguroitu. Tarvittavat paketit:
- Django
- Pillow (kuvankäsittely)
- pydicom (DICOM-tiedostot)
- numpy (numeerinen laskenta)

### 2. Tietokannan alustus

```powershell
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py makemigrations
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py migrate
```

### 3. Kehityspalvelimen käynnistys

```powershell
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py runserver
```

Sovellus on käytettävissä osoitteessa: http://127.0.0.1:8000/

## Versionhallinta

Projekti käyttää Git-versionhallintaa. Repositorio on alustettu ja ensimmäinen commit tehty.

### Git-komennot

```bash
# Tarkista muutokset
git status

# Lisää muutokset
git add .

# Tallenna muutokset
git commit -m "Kuvaa muutoksia"

# Näytä historia
git log --oneline
```

### Huomioita versionhallinnassa

- **DICOM-tiedostoja ei tallenneta** versionhallintaan niiden koon ja yksityisyyden vuoksi
- **Tietokanta (db.sqlite3)** ei ole mukana versionhallinnassa
- **Virtuaaliympäristö (.venv/)** on jätetty pois
- **__pycache__/ kansiot** sivuutetaan automaattisesti

## Kansiorakenne kuvaille

Luo kuvat `mri_images/` kansioon seuraavan rakenteen mukaisesti:

```
mri_images/
├── brain/          # Anatomian alue
│   ├── 1/         # Ensimmäinen kuvasarja
│   │   ├── slice001.dcm
│   │   ├── slice002.dcm
│   │   └── ...
│   └── 2/         # Toinen kuvasarja
│       ├── slice001.dcm
│       ├── slice002.dcm
│       └── ...
├── spine/         # Toinen anatomian alue
│   ├── 1/
│   └── 2/
└── ...
```

### Tuetut tiedostoformaatit

- **DICOM**: `.dcm` (MRI, CT, röntgen)
- **Kuvat**: `.png`, `.jpg`, `.jpeg`

## Käyttöohje

### Peruskäyttö

1. **Anatomian valinta**: Klikkaa vasemmalla anatomian aluetta
2. **Leikkeiden selaus**: Käytä liukusäädintä tai navigointipainikkeita
3. **Ikkunointi**: Säädä window center ja window width -arvoja
4. **Nollaus**: Palauta ikkunointiasetukset alkuperäisiksi

### Näppäinkomennot

- `←/→`: Edellinen/Seuraava leike
- `Home/End`: Ensimmäinen/Viimeinen leike
- `Ctrl+R`: Nollaa ikkunointiasetukset

### Ikkunointi (Window/Level)

- **Window Center**: Harmaaarvotason keskipiste
- **Window Width**: Näytettävä harmaaarvovalikoima
- Optimoi kontrasti anatomian mukaan

## Tekninen toteutus

### Backend (Django)

- **Models**: `AnatomyFolder`, `ImagePair`
- **Views**: Kuvien lataus ja käsittely
- **API**: RESTful endpointit kuvatiedoille

### Frontend

- **Bootstrap 5**: Responsiivinen UI
- **JavaScript**: Dynaaminen sisältö ja navigointi
- **CSS**: Mukautetut tyylit

### Kuvankäsittely

- **DICOM**: pydicom-kirjasto
- **Ikkunointi**: Numpy-pohjaiset laskutoimitukset
- **Optimointi**: Kuvien välimuistitus

## Kehityshistoria

**v1.0.0** (Initial Release)
- Perus Django-sovellus rinnakkaisella kuvanäytöllä
- DICOM-tiedostojen tuki
- Ikkunointi-ominaisuudet
- Synkroninen pikseliarvojen näyttö
- AEC Rater DB -kansiorakenteen tuki
- Lääketieteellinen käyttöliittymä
- Automaattinen ja manuaalinen ikkunointi
- Kudostyyppikohtaiset esiasetukset

## Tekijätiedot

Kehitetty Python 3.12.5 + Django 5.2.7 ympäristössä VS Code -editorilla.

## Lisenssi

Projekti kehityskäytössä.

## Kehitystyö

### Lisäominaisuuksia

- [ ] Kuvien zoomaus ja panorointi
- [ ] Mittaustyökalut
- [ ] Annotaatiot
- [ ] Kuvien vienti
- [ ] Käyttäjähallinta
- [ ] Tietokannan tallennus vertailuille

### Debugging

Kehityksen aikana:
```powershell
# Django debug-tiedot
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py shell

# Lokitiedot
tail -f logs/django.log
```

## Yhteystiedot

Kehittäjä: Medical Image Viewer
Versio: 1.0.0
Luotu: Lokakuu 2025