"""Application preferences."""

from __future__ import annotations

import json
from pathlib import Path

from app_paths import data_dir as app_data_dir

LANGUAGES = {
    "Bosnian": {
        "Company": "Firma", "Goods": "Roba", "Services": "Usluge", "Customers": "Kupci",
        "Invoices": "Racuni", "Quotes": "Predracuni", "Delivery notes": "Otpremnice",
        "Reports": "Izvjestaji", "Analysis": "Analiza",
        "Settings": "Podesavanja", "Maintenance": "Odrzavanje", "Help": "Pomoc",
    },
    "English": {
        "Company": "Company", "Goods": "Goods", "Services": "Services", "Customers": "Customers",
        "Invoices": "Invoices", "Quotes": "Quotes", "Delivery notes": "Delivery notes",
        "Reports": "Reports", "Analysis": "Analysis",
        "Settings": "Settings", "Maintenance": "Maintenance", "Help": "Help",
    },
    "Serbian": {
        "Company": "Firma", "Goods": "Roba", "Services": "Usluge", "Customers": "Kupci",
        "Invoices": "Racuni", "Quotes": "Predracuni", "Delivery notes": "Otpremnice",
        "Reports": "Izvjestaji", "Analysis": "Analiza",
        "Settings": "Podesavanja", "Maintenance": "Odrzavanje", "Help": "Pomoc",
    },
    "Croatian": {
        "Company": "Tvrtka", "Goods": "Roba", "Services": "Usluge", "Customers": "Kupci",
        "Invoices": "Racuni", "Quotes": "Ponude", "Delivery notes": "Otpremnice",
        "Reports": "Izvjestaji", "Analysis": "Analiza",
        "Settings": "Postavke", "Maintenance": "Odrzavanje", "Help": "Pomoc",
    },
    "German": {
        "Company": "Firma", "Goods": "Waren", "Services": "Leistungen", "Customers": "Kunden",
        "Invoices": "Rechnungen", "Quotes": "Angebote", "Delivery notes": "Lieferscheine",
        "Reports": "Berichte", "Analysis": "Analyse",
        "Settings": "Einstellungen", "Maintenance": "Wartung", "Help": "Hilfe",
    },
}


class SettingsStore:
    def __init__(self, data_dir: Path | None = None) -> None:
        self.file = (data_dir or app_data_dir()) / "settings.json"

    def language(self) -> str:
        if not self.file.is_file():
            return "Bosnian"
        try:
            value = json.loads(self.file.read_text(encoding="utf-8")).get("language", "Bosnian")
            return value if value in LANGUAGES else "Bosnian"
        except (OSError, TypeError, ValueError, json.JSONDecodeError):
            return "Bosnian"

    def save_language(self, language: str) -> None:
        if language not in LANGUAGES:
            raise ValueError("unsupported language")
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps({"language": language}, indent=2), encoding="utf-8")
