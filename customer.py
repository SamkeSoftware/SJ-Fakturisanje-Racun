"""Customer records stored inside each company's folder."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from company import Company, CompanyStore


@dataclass
class Customer:
    code: str
    name: str
    city: str = ""
    address: str = ""
    contact: str = ""
    bank_account: str = ""
    pib: str = ""
    jib: str = ""
    vat_rate: str = "0"


class CustomerStore:
    def __init__(self, company: Company, companies: CompanyStore | None = None) -> None:
        self.company = company
        company_store = companies or CompanyStore()
        self.file = company_store.companies_dir / company_store._folder_name(company) / "customers.json"

    def list_customers(self) -> list[Customer]:
        if not self.file.is_file():
            return []
        try:
            data = json.loads(self.file.read_text(encoding="utf-8"))
            return [Customer(**entry) for entry in data]
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot read customer data: {exc}") from exc

    def save_all(self, customers: list[Customer]) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(
            json.dumps([asdict(customer) for customer in customers], indent=2),
            encoding="utf-8",
        )
