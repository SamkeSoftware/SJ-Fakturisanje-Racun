"""Company records and isolated on-disk storage."""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from app_paths import data_dir as app_data_dir


@dataclass
class Company:
    code: str
    name: str
    region: str = ""
    owner: str = ""
    city: str = ""
    invoice_city: str = ""
    address: str = ""
    bank_account: str = ""
    id_number: str = ""
    vat_number: str = ""
    vat_payer: bool = False
    contact: str = ""
    currency: str = "BAM"


class CompanyStore:
    def __init__(self, data_dir: Path | None = None) -> None:
        base = data_dir or app_data_dir()
        self.companies_dir = base / "companies"
        self.companies_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _folder_name(company: Company) -> str:
        value = re.sub(r"[^A-Za-z0-9._-]+", "_", company.code.strip() or company.name.strip())
        return value.strip("._") or "company"

    def _company_path(self, company: Company) -> Path:
        return self.companies_dir / self._folder_name(company)

    def list_companies(self) -> list[Company]:
        companies = []
        for path in sorted(self.companies_dir.iterdir()):
            file = path / "company.json"
            if path.is_dir() and file.is_file():
                try:
                    companies.append(Company(**json.loads(file.read_text(encoding="utf-8"))))
                except (OSError, TypeError, ValueError, json.JSONDecodeError):
                    continue
        return companies

    def save(self, company: Company, original_code: str | None = None) -> None:
        target = self._company_path(company)
        if original_code and original_code != company.code:
            old = self.companies_dir / re.sub(r"[^A-Za-z0-9._-]+", "_", original_code).strip("._")
            if old.exists() and old != target:
                old.rename(target)
        target.mkdir(parents=True, exist_ok=True)
        for name in ("products", "services", "invoices"):
            (target / name).mkdir(exist_ok=True)
        (target / "company.json").write_text(
            json.dumps(asdict(company), indent=2), encoding="utf-8"
        )

    def delete(self, company: Company) -> None:
        path = self._company_path(company)
        if not path.exists():
            return
        for child in sorted(path.rglob("*"), reverse=True):
            if child.is_file():
                child.unlink()
            elif child.is_dir():
                child.rmdir()
        path.rmdir()
