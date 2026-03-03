from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, List, Literal

import numpy as np
import pandas as pd

from server.repositories.repository import Repository

Granularity = Literal["day", "week", "month"]

SALES_USECOLS = ["SalesDate", "SalesDollars", "SalesQuantity", "ExciseTax", "Store", "VendorName", "Classification", "SalesPrice"]
PURCHASES_USECOLS = ["ReceivingDate", "Dollars"]

def _bucket(dt: pd.Series, granularity: Granularity) -> pd.Series:
    if granularity == "day":
        return dt.dt.to_period("D").dt.to_timestamp()
    if granularity == "week":
        return dt.dt.to_period("W-MON").dt.start_time
    return dt.dt.to_period("M").dt.to_timestamp()

def _dt_to_iso(dt: Optional[pd.Timestamp]) -> Optional[str]:
    if dt is None or pd.isna(dt):
        return None
    return dt.date().isoformat()

def _parse_date_range(start_date: Optional[str], end_date: Optional[str]) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
    return (pd.to_datetime(start_date) if start_date else None,
            pd.to_datetime(end_date) if end_date else None)

def _date_filter(df: pd.DataFrame, col: str, start_ts: Optional[pd.Timestamp], end_ts: Optional[pd.Timestamp]) -> pd.DataFrame:
    if start_ts is not None:
        df = df[df[col] >= start_ts]
    if end_ts is not None:
        df = df[df[col] <= end_ts]
    return df

@dataclass
class DatasetsInsightsRepository:
    raw: Repository

    def purchases_date_range(self) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
        df = self.raw.read_csv("purchases", usecols=["ReceivingDate"], parse_dates=["ReceivingDate"])
        return df["ReceivingDate"].min(), df["ReceivingDate"].max()

    def sales_date_range(self) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
        smin = None
        smax = None
        any_sales = False
        for ch in self.raw.sales_chunks(usecols=["SalesDate"], parse_dates=["SalesDate"]):
            any_sales = True
            if ch.empty:
                continue
            mn = ch["SalesDate"].min()
            mx = ch["SalesDate"].max()
            smin = mn if smin is None else min(smin, mn)
            smax = mx if smax is None else max(smax, mx)
        if not any_sales:
            return None, None
        return smin, smax

    def sales_timeseries(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        granularity: Granularity,
        subtract_excise: bool,
    ) -> pd.DataFrame:
        start_ts, end_ts = _parse_date_range(start_date, end_date)

        partials: List[pd.DataFrame] = []
        for ch in self.raw.sales_chunks(usecols=SALES_USECOLS, parse_dates=["SalesDate"]):
            if ch.empty:
                continue
            ch = _date_filter(ch, "SalesDate", start_ts, end_ts)
            if ch.empty:
                continue

            revenue = ch["SalesDollars"].astype("float64")
            if subtract_excise and "ExciseTax" in ch.columns:
                revenue = revenue - ch["ExciseTax"].fillna(0.0).astype("float64")

            bucket = _bucket(ch["SalesDate"], granularity)
            agg = pd.DataFrame({
                "bucket": bucket,
                "revenue": revenue,
                "units": ch["SalesQuantity"].astype("float64"),
            }).groupby("bucket", as_index=False).sum(numeric_only=True)
            partials.append(agg)

        if not partials:
            return pd.DataFrame(columns=["bucket", "revenue", "units"])

        out = pd.concat(partials, ignore_index=True).groupby("bucket", as_index=False).sum(numeric_only=True)
        out = out.sort_values("bucket")
        return out

    def purchases_timeseries(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        granularity: Granularity,
    ) -> pd.DataFrame:
        start_ts, end_ts = _parse_date_range(start_date, end_date)

        df = self.raw.read_csv(
            "purchases",
            usecols=PURCHASES_USECOLS,
            parse_dates=["ReceivingDate"],
        )
        df = _date_filter(df, "ReceivingDate", start_ts, end_ts)
        if df.empty:
            return pd.DataFrame(columns=["bucket", "purchase_dollars"])

        bucket = _bucket(df["ReceivingDate"], granularity)
        out = pd.DataFrame({"bucket": bucket, "purchase_dollars": df["Dollars"].astype("float64")}) \
            .groupby("bucket", as_index=False).sum(numeric_only=True) \
            .sort_values("bucket")
        return out

    def top_categories_sales(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        subtract_excise: bool,
        top_k: int,
    ) -> dict[str, pd.DataFrame]:
        start_ts, end_ts = _parse_date_range(start_date, end_date)

        store_parts: List[pd.DataFrame] = []
        vendor_parts: List[pd.DataFrame] = []
        class_parts: List[pd.DataFrame] = []

        for ch in self.raw.sales_chunks(usecols=SALES_USECOLS, parse_dates=["SalesDate"]):
            if ch.empty:
                continue
            ch = _date_filter(ch, "SalesDate", start_ts, end_ts)
            if ch.empty:
                continue

            revenue = ch["SalesDollars"].astype("float64")
            if subtract_excise and "ExciseTax" in ch.columns:
                revenue = revenue - ch["ExciseTax"].fillna(0.0).astype("float64")

            store_parts.append(pd.DataFrame({"Store": ch["Store"], "revenue": revenue}).groupby("Store", as_index=False).sum())
            if "VendorName" in ch.columns:
                v = ch["VendorName"].astype("string").fillna("").str.strip()
                vendor_parts.append(pd.DataFrame({"VendorName": v, "revenue": revenue}).groupby("VendorName", as_index=False).sum())
            if "Classification" in ch.columns:
                class_parts.append(pd.DataFrame({"Classification": ch["Classification"], "revenue": revenue}).groupby("Classification", as_index=False).sum())

        def _reduce(parts: List[pd.DataFrame], key: str) -> pd.DataFrame:
            if not parts:
                return pd.DataFrame(columns=[key, "revenue"])
            out = pd.concat(parts, ignore_index=True).groupby(key, as_index=False).sum(numeric_only=True)
            out = out.sort_values("revenue", ascending=False).head(int(top_k))
            return out

        return {
            "top_stores": _reduce(store_parts, "Store"),
            "top_vendors": _reduce(vendor_parts, "VendorName"),
            "by_classification": _reduce(class_parts, "Classification"),
        }

    def sales_price_histogram(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        bins: int = 30,
    ) -> pd.DataFrame:
        start_ts, end_ts = _parse_date_range(start_date, end_date)
        vals = []

        for ch in self.raw.sales_chunks(usecols=["SalesDate", "SalesPrice"], parse_dates=["SalesDate"]):
            if ch.empty:
                continue
            ch = _date_filter(ch, "SalesDate", start_ts, end_ts)
            if ch.empty:
                continue
            sp = ch["SalesPrice"].dropna().astype("float64")
            if not sp.empty:
                vals.append(sp.to_numpy())

        if not vals:
            return pd.DataFrame(columns=["bin_left", "count"])

        allv = np.concatenate(vals)
        counts, edges = np.histogram(allv, bins=int(bins))
        return pd.DataFrame({"bin_left": edges[:-1], "count": counts})