import os
from pathlib import Path

import pyreadstat
from dotenv import load_dotenv

load_dotenv()


def get_finscope_root() -> Path:
    """Return the root directory containing FinScope raw data and outputs.

    Expects FINSCOPE_ROOT to point to the folder containing dta/, sav/,
    excel/, questionnaires/, and harmonised/.
    """
    raw = os.getenv("FINSCOPE_ROOT")
    if not raw or not raw.strip():
        raise ValueError(
            "FINSCOPE_ROOT environment variable is not set. "
            "Copy .env.example to .env and set FINSCOPE_ROOT."
        )
    return Path(raw.strip().strip('"').strip("'")).expanduser()


def get_harmonised_dir() -> Path:
    """Return the private directory for harmonised respondent microdata.

    Uses FINSCOPE_HARMONISED_ROOT if set (useful when FINSCOPE_ROOT is a
    read-only SharePoint sync and exports are staged before upload);
    otherwise defaults to FINSCOPE_ROOT/harmonised.
    """
    override = os.getenv("FINSCOPE_HARMONISED_ROOT")
    if override and override.strip():
        return Path(override.strip().strip('"').strip("'")).expanduser()
    return get_finscope_root() / "harmonised"


def get_finscope_path(year: int) -> Path:
    """Construct the path to the canonical FinScope Stata file for a survey year."""
    return get_finscope_root() / "dta" / f"FS_{int(year)}.dta"


def load_finscope_data(year: int, usecols=None):
    """Load FinScope Stata data and metadata for a specific survey year."""
    file_path = get_finscope_path(year)
    if not file_path.exists():
        raise FileNotFoundError(f"FinScope data file for {year} not found at: {file_path}")

    data, metadata = pyreadstat.read_dta(str(file_path), usecols=usecols)
    print(f"Successfully loaded FinScope {year} data: {len(data)} rows")
    return data, metadata


def load_finscope_sav(year: int, usecols=None):
    """Load FinScope SPSS (.sav) data and metadata for a specific survey year."""
    file_path = get_finscope_root() / "sav" / f"FS_{int(year)}.sav"
    if not file_path.exists():
        raise FileNotFoundError(f"FinScope .sav data file for {year} not found at: {file_path}")

    data, metadata = pyreadstat.read_sav(str(file_path), usecols=usecols)
    print(f"Successfully loaded FinScope {year} .sav data: {len(data)} rows")
    return data, metadata
