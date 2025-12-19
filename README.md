# Medical Image Grader

Interactive Django tool for rating diagnostic quality of paired MRI and CBCT slices. The UI serves two synchronized viewers with HU windowing, comparison tracking, Elo-style ranking, and smart transitive inference to reduce redundant reviews.

![Django 5.2](https://img.shields.io/badge/Django-5.2-green) ![Python 3.12](https://img.shields.io/badge/Python-3.12-blue)

## Highlights

- Authenticated sessions with per-user statistics and admin review
- Randomized anatomy selection from the configured AEC Rater dataset
- Real-time HU window and level controls, presets, auto-windowing, and pixel probes
- Stored comparison sessions plus Elo rating mode for whole-folder quality scoring
- Smart comparison mode that infers additional relationships transitively
- REST helpers for DICOM metadata, pixel sampling, and ranking dashboards

## Requirements

- Python 3.12 (3.10+ works, but the project targets 3.12)
- pip and virtualenv tooling
- MRI or CBCT dataset laid out under `VA/<Main>/<Sub>/{1,2}`
- SQLite by default; PostgreSQL supported via `psycopg2-binary`

Install Python dependencies:

```bash
pip install -r requirements.txt
```

## Local Setup

```bash
# 1. Clone
git clone https://github.com/Skullervo/Image_Grader.git
cd Image_Grader

# 2. Virtual environment
python -m venv .venv
.venv\Scripts\activate     # Windows
# source .venv/bin/activate  # Linux / macOS / WSL

# 3. Dependencies
pip install -r requirements.txt

# 4. Environment
cp .env.example .env
```

Open `.env` and set the absolute path to your DICOM root. Minimum keys:

| Key | Description |
| --- | --- |
| `AEC_RATER_DB_PATH` | Root folder containing `VA/H/J/1/` etc. Sample data sits in `sample_data`. |
| `DJANGO_SECRET_KEY` | Long random string; regenerate for production. |
| `ALLOWED_HOSTS` | Comma separated hostnames. |

```bash
# 5. Database
python manage.py migrate

# 6. (Optional) admin user
python manage.py createsuperuser

# 7. Run
python manage.py runserver
```

Visit http://127.0.0.1:8000. The default admin credentials (`admin` / `admin123`) come from `.env` and should be changed immediately outside local testing.

## Commissioning (with AEC rater data)

1. Copy `.env.example` to `.env` and set `AEC_RATER_DB_PATH` to the directory that holds your `VA` tree.
2. Run `python manage.py migrate` to initialize the SQLite database.
3. Create a superuser with `python manage.py createsuperuser` if you plan to use Django admin.
4. Place sample DICOMs inside `sample_data` or point the environment variable at a secure dataset before starting the server.
5. Launch the development server with `python manage.py runserver` and log in using the credentials you configured.

## Data Layout

```
AEC Rater DB/
└── VA/
    ├── H/
    │   ├── J/
    │   │   ├── 1/  (DICOM slices)
    │   │   └── 2/
    │   └── ...
    └── K/
        └── ...
```

Each anatomy contributes two folders (`1` versus `2`) that the viewer pairs slice-by-slice. The included `sample_data` tree mirrors the expected structure so you can validate the tooling before connecting protected studies.

## Using the Viewer

- Random anatomy: the sidebar button loads a random VA/H or VA/K combination, preloads paired slices, and enables navigation controls.
- Windowing: adjust center and width sliders, click presets (brain, bone, soft tissue), or invoke auto-windowing per slice. A pixel probe overlays HU readings for cursor coordinates.
- Comparison mode: authenticated users toggle comparison mode to log decisions, start or finish sessions, and review aggregated win rates inside `viewer/templates/viewer/results.html`.
- Elo mode: runs folder-versus-folder scoring (`H_J_1` versus `H_J_2`) using Glicko-like updates and reports convergence plus leaderboards.
- Smart comparison: the `/smart/` interface selects only non-implied pairs, applies transitive closure, and tracks coverage via `ComparisonProgress`. This keeps workloads small even with many anatomy combinations.

## Development Notes

- Project entry point: `viewer` Django app.
- Imaging helpers live in `viewer/views.py` and stream processed PNGs derived from DICOM using `pydicom`, `Pillow`, and `numpy`.
- Smart and Elo logic is isolated in `viewer/smart_comparison.py` and `viewer/elorating.py` with dedicated models for persistence.
- Static assets: `static/css/style.css` and `static/js/viewer.js`.
- Run the test suite with `python manage.py test viewer`.

## Deployment Tips

- Set `DEBUG=False`, craft a unique `DJANGO_SECRET_KEY`, and supply `ALLOWED_HOSTS`.
- Point `AEC_RATER_DB_PATH` to a mounted read-only dataset on the server; the app never mutates the files.
- Switch to PostgreSQL by adding `DATABASE_URL` or the explicit `DATABASE_*` keys in `.env` and updating `mri_rater/settings.py` accordingly.
- Serve static files through WhiteNoise or a CDN; collect with `python manage.py collectstatic`.

## Troubleshooting

- AEC Rater DB missing: the UI shows a warning if `AEC_RATER_DB_PATH` is wrong. Confirm the folder exists and that the process has read permissions.
- Blank images: ensure DICOMs include pixel data. For unconventional HU scaling, set Rescale slope and intercept in the files or adapt `get_image` in `viewer/views.py`.
- Comparisons not saving: comparison and Elo endpoints require authentication. Verify CSRF tokens are included and that the session cookie is present.
- Smart comparison stuck: clear inferred graphs per anatomy type via Django admin (`SmartComparison` entries) or add new studies so `_get_available_images` finds folders.

## Additional Docs

- `sample_data/README.md` explains the expected folder hierarchy.
- Archived Docker or setup scripts are kept in `archived_files/` for reference but are not part of the active workflow.

---

Built by KaamosWare for medical image quality assessment.