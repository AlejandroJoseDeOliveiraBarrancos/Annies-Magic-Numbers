from __future__ import annotations
from dataclasses import dataclass
from typing import Iterator, Optional
import pandas as pd

from server.repositories.datasource import DataSource
from server.config import settings

@dataclass
class Repository:
    source: DataSource

    FILES = {
        "purchase_prices": "2017PurchasePricesDec.csv",
        "begin_inventory": "BegInvFINAL12312016.csv",
        "end_inventory": "EndInvFINAL12312016.csv",
        "vendor_invoices": "InvoicePurchases12312016.csv",
        "purchases": "PurchasesFINAL12312016.csv",
        "sales": "SalesFINAL12312016.csv",
    }

    def read_csv(self, key: str, usecols: Optional[list[str]] = None, **kwargs) -> pd.DataFrame:
        with self.source.open(self.FILES[key]) as f:
            return pd.read_csv(f, usecols=usecols, **kwargs)

    def sales_chunks(self, usecols: Optional[list[str]] = None, chunksize: Optional[int] = None, **kwargs) -> Iterator[pd.DataFrame]:
        if chunksize is None:
            chunksize = settings.SALES_CHUNKSIZE
        with self.source.open(self.FILES["sales"]) as f:
            yield from pd.read_csv(f, usecols=usecols, chunksize=chunksize, **kwargs)
