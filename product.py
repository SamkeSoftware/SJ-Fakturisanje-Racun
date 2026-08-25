"""Company-specific products and services."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from company import Company, CompanyStore


@dataclass
class Product:
    code: str
    name: str
    unit: str = "pcs"
    price: str = "0"


class ProductStore:
    def __init__(self, company: Company, kind: str, companies: CompanyStore | None = None) -> None:
        if kind not in ("products", "services"):
            raise ValueError("kind must be products or services")
        company_store = companies or CompanyStore()
        folder = company_store.companies_dir / company_store._folder_name(company)
        self.file = folder / kind / "items.json"

    def list(self) -> list[Product]:
        if not self.file.is_file():
            return []
        try:
            return [Product(**item) for item in json.loads(self.file.read_text(encoding="utf-8"))]
        except (OSError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError(f"cannot read catalog data: {exc}") from exc

    def save_all(self, products: list[Product]) -> None:
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps([asdict(item) for item in products], indent=2),
                             encoding="utf-8")
