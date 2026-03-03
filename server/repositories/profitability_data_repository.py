from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator, Optional, Literal, Tuple, List

import numpy as np
import pandas as pd

from server.repositories.repository import Repository
from server.repositories.profitability_models import (
    TopProductProfitability,
    TopBrandProfitability,
    LossMakerRecommendation,
    ComputationMeta,
    DataCoverage,
)

ProductKey = Literal["inventory_id", "brand_desc_size"]
LossLevel = Literal["product", "brand"]

PURCHASES_DTYPES = {
    "Store": "int32",
    "Brand": "int32",
    "VendorNumber": "int32",
    "PONumber": "int32",
    "Quantity": "int32",
    "Classification": "int8",
    "PurchasePrice": "float64",
    "Dollars": "float64",
}
PURCHASES_PARSE_DATES = ["ReceivingDate"]

VENDOR_INVOICES_DTYPES = {"PONumber": "int32", "VendorNumber": "int32", "Freight": "float64"}

PURCHASE_PRICES_DTYPES = {"Brand": "int32", "VendorNumber": "int32", "PurchasePrice": "float64"}

SALES_DTYPES = {
    "Store": "int32",
    "Brand": "int32",
    "VendorNo": "int32",
    "SalesQuantity": "int32",
    "Classification": "int8",
    "SalesDollars": "float64",
    "SalesPrice": "float64",
    "ExciseTax": "float64",
}
SALES_PARSE_DATES = ["SalesDate"]


def _strip_vendor(df: pd.DataFrame) -> pd.DataFrame:
    for c in df.columns:
        if c.lower() == "vendorname":
            df[c] = df[c].astype("string").str.strip()
    return df

def _parse_date_range(
    start_date: Optional[str], end_date: Optional[str]
) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
    """Parse start/end once per request; pass timestamps to avoid repeated parsing."""
    start_ts = pd.to_datetime(start_date) if start_date else None
    end_ts = pd.to_datetime(end_date) if end_date else None
    return start_ts, end_ts


def _date_filter(
    df: pd.DataFrame,
    col: str,
    start_ts: Optional[pd.Timestamp],
    end_ts: Optional[pd.Timestamp],
) -> pd.DataFrame:
    if start_ts is not None:
        df = df[df[col] >= start_ts]
    if end_ts is not None:
        df = df[df[col] <= end_ts]
    return df

def _dt_to_iso(dt: Optional[pd.Timestamp]) -> Optional[str]:
    if dt is None or pd.isna(dt):
        return None
    return dt.date().isoformat()


def _top_products_to_results(out: pd.DataFrame, product_key: ProductKey) -> list[TopProductProfitability]:
    if out.empty:
        return []
    results: list[TopProductProfitability] = []
    for r in out.to_dict(orient="records"):
        if product_key == "inventory_id":
            results.append(
                TopProductProfitability(
                    inventory_id=str(r["InventoryId"]),
                    brand=int(r["Brand"]) if not pd.isna(r.get("Brand")) else -1,
                    description=str(r["Description"]) if r.get("Description") is not None and not pd.isna(r.get("Description")) else "",
                    size=str(r["Size"]) if r.get("Size") is not None and not pd.isna(r.get("Size")) else "",
                    revenue=float(r["revenue"]),
                    cogs=float(r["cogs"]),
                    profit=float(r["profit"]),
                    margin_pct=None if pd.isna(r["margin_pct"]) else float(r["margin_pct"]),
                    units_sold=int(r["units_sold"]),
                )
            )
        else:
            results.append(
                TopProductProfitability(
                    inventory_id=f'{int(r["Brand"])}|{r["Description"]}|{r["Size"]}',
                    brand=int(r["Brand"]),
                    description=str(r["Description"]),
                    size=str(r["Size"]),
                    revenue=float(r["revenue"]),
                    cogs=float(r["cogs"]),
                    profit=float(r["profit"]),
                    margin_pct=None if pd.isna(r["margin_pct"]) else float(r["margin_pct"]),
                    units_sold=int(r["units_sold"]),
                )
            )
    return results

@dataclass
class ProfitabilityDataRepository:
    raw: Repository

    def _purchases_typed(self) -> pd.DataFrame:
        cols = [
            "InventoryId","Store","Brand","Description","Size",
            "VendorNumber","VendorName","PONumber",
            "ReceivingDate","PurchasePrice","Quantity","Dollars","Classification"
        ]
        df = self.raw.read_csv(
            "purchases",
            usecols=cols,
            dtype={k: v for k, v in PURCHASES_DTYPES.items() if k in cols},
            parse_dates=PURCHASES_PARSE_DATES,
        )
        df = _strip_vendor(df)
        return df

    def _vendor_invoices_typed(self) -> pd.DataFrame:
        cols = ["PONumber","VendorNumber","Freight"]
        return self.raw.read_csv(
            "vendor_invoices",
            usecols=cols,
            dtype={k: v for k, v in VENDOR_INVOICES_DTYPES.items() if k in cols},
        )

    def _purchase_prices_typed(self) -> pd.DataFrame:
        cols = ["Brand","Description","Size","PurchasePrice","VendorNumber"]
        df = self.raw.read_csv(
            "purchase_prices",
            usecols=cols,
            dtype={k: v for k, v in PURCHASE_PRICES_DTYPES.items() if k in cols},
        )
        df = _strip_vendor(df)
        return df

    def _sales_chunks_typed(self) -> Iterator[pd.DataFrame]:
        cols = [
            "InventoryId","Store","Brand","Description","Size",
            "SalesQuantity","SalesDollars","SalesPrice","SalesDate",
            "ExciseTax","VendorNo","VendorName","Classification"
        ]
        dtype = {k: v for k, v in SALES_DTYPES.items() if k in cols}
        for ch in self.raw.sales_chunks(
            usecols=cols,
            dtype=dtype,
            parse_dates=SALES_PARSE_DATES,
        ):
            ch = _strip_vendor(ch)
            if "VendorNo" in ch.columns:
                ch = ch.rename(columns={"VendorNo": "VendorNumber"})
            yield ch

    def _purchases_date_range(self) -> Tuple[Optional[pd.Timestamp], Optional[pd.Timestamp]]:
        """Read only ReceivingDate to get min/max; avoids loading full purchases."""
        df = self.raw.read_csv(
            "purchases",
            usecols=["ReceivingDate"],
            parse_dates=["ReceivingDate"],
        )
        pmin = df["ReceivingDate"].min()
        pmax = df["ReceivingDate"].max()
        return pmin, pmax

    def _compute_coverage(
        self,
        start_ts: Optional[pd.Timestamp],
        end_ts: Optional[pd.Timestamp],
        *,
        sales_min_ts: Optional[pd.Timestamp] = None,
        sales_max_ts: Optional[pd.Timestamp] = None,
    ) -> DataCoverage:
        """Build coverage. When sales_min_ts/sales_max_ts are provided, skip sales scan. Uses pre-parsed start_ts/end_ts."""
        notes: List[str] = []

        pmin, pmax = self._purchases_date_range()

        smin = sales_min_ts
        smax = sales_max_ts
        if smin is None and smax is None:
            any_sales = False
            for ch in self._sales_chunks_typed():
                any_sales = True
                if ch.empty:
                    continue
                mn, mx = ch["SalesDate"].min(), ch["SalesDate"].max()
                smin = mn if smin is None else min(smin, mn)
                smax = mx if smax is None else max(smax, mx)
            if not any_sales:
                notes.append("Sales dataset could not be read in chunks (empty iterator).")

        if start_ts is not None and smin is not None and start_ts < smin:
            notes.append("Requested start_date is earlier than available SalesDate coverage (within filtered scan).")
        if end_ts is not None and smax is not None and end_ts > smax:
            notes.append("Requested end_date is later than available SalesDate coverage (within filtered scan).")

        return DataCoverage(
            sales_min_date=_dt_to_iso(smin),
            sales_max_date=_dt_to_iso(smax),
            purchases_min_date=_dt_to_iso(pmin),
            purchases_max_date=_dt_to_iso(pmax),
            notes=notes,
        )

    def _allocate_freight_to_purchases(self, purchases: pd.DataFrame, invoices: pd.DataFrame) -> pd.DataFrame:
        p = purchases.merge(invoices[["PONumber","Freight"]], on="PONumber", how="left")
        p["Freight"] = p["Freight"].fillna(0.0)

        p["po_dollars"] = p.groupby("PONumber")["Dollars"].transform("sum")
        p["po_dollars"] = p["po_dollars"].replace(0, np.nan)
        p["freight_alloc"] = p["Freight"] * (p["Dollars"] / p["po_dollars"])

        p["landed_dollars"] = p["Dollars"] + p["freight_alloc"]
        p["landed_unit_price"] = p["landed_dollars"] / p["Quantity"].replace(0, np.nan)

        p["PurchasePrice"] = p["landed_unit_price"].fillna(p["PurchasePrice"])
        p["Dollars"] = p["PurchasePrice"] * p["Quantity"]

        return p.drop(columns=["Freight","po_dollars","freight_alloc","landed_dollars","landed_unit_price"], errors="ignore")

    def _unit_cost_by_inventory_id(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        include_freight: bool,
        use_purchase_prices_fallback: bool,
    ) -> pd.DataFrame:
        start_ts, end_ts = _parse_date_range(start_date, end_date)
        purchases = self._purchases_typed()
        purchases = _date_filter(purchases, "ReceivingDate", start_ts, end_ts)

        if include_freight:
            invoices = self._vendor_invoices_typed()
            purchases = self._allocate_freight_to_purchases(purchases, invoices)

        cost = purchases.groupby("InventoryId", as_index=False).agg(
            purchased_units=("Quantity","sum"),
            purchase_cost=("Dollars","sum"),
            Brand=("Brand","first"),
            Description=("Description","first"),
            Size=("Size","first"),
        )
        cost["unit_cost"] = cost["purchase_cost"] / cost["purchased_units"].replace(0, np.nan)

        if use_purchase_prices_fallback:
            ref = self._purchase_prices_typed().dropna(subset=["Brand","Description","Size","PurchasePrice"])
            ref = ref.groupby(["Brand","Description","Size"], as_index=False).agg(ref_unit_cost=("PurchasePrice","median"))

            cost = cost.merge(ref, on=["Brand","Description","Size"], how="left")
            cost["unit_cost"] = cost["unit_cost"].fillna(cost["ref_unit_cost"])
            cost = cost.drop(columns=["ref_unit_cost"], errors="ignore")

        cost["unit_cost"] = cost["unit_cost"].fillna(0.0)
        return cost[["InventoryId","unit_cost","Brand","Description","Size"]]

    def _product_key_cols(self, product_key: ProductKey) -> list[str]:
        if product_key == "inventory_id":
            return ["InventoryId"]
        return ["Brand","Description","Size"]

    def top_products_profitability(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        product_key: ProductKey,
        top_n: int,
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        use_purchase_prices_fallback: bool,
    ) -> Tuple[ComputationMeta, list[TopProductProfitability]]:
        start_ts, end_ts = _parse_date_range(start_date, end_date)
        unit_cost_df = self._unit_cost_by_inventory_id(
            start_date=start_date,
            end_date=end_date,
            include_freight=include_freight,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )
        uc_dict = dict(
            zip(
                unit_cost_df["InventoryId"].to_numpy(),
                unit_cost_df["unit_cost"].to_numpy(),
            )
        )

        key_cols = self._product_key_cols(product_key)
        partials: List[pd.DataFrame] = []
        smin: Optional[pd.Timestamp] = None
        smax: Optional[pd.Timestamp] = None

        for ch in self._sales_chunks_typed():
            ch = _date_filter(ch, "SalesDate", start_ts, end_ts)
            if ch.empty:
                continue
            mn, mx = ch["SalesDate"].min(), ch["SalesDate"].max()
            smin = mn if smin is None else min(smin, mn)
            smax = mx if smax is None else max(smax, mx)

            revenue = ch["SalesDollars"].copy()
            if subtract_excise and "ExciseTax" in ch.columns:
                revenue = revenue - ch["ExciseTax"].fillna(0.0)
            unit_cost = ch["InventoryId"].map(uc_dict).fillna(0.0)
            ch2 = pd.DataFrame(
                {
                    **{c: ch[c] for c in key_cols},
                    "revenue": revenue,
                    "units_sold": ch["SalesQuantity"],
                    "cogs": ch["SalesQuantity"] * unit_cost,
                }
            )
            ch2["profit"] = ch2["revenue"] - ch2["cogs"]
            agg = ch2.groupby(key_cols, as_index=False, observed=True).sum(numeric_only=True)
            partials.append(agg)

        out = (
            pd.concat(partials, ignore_index=True).groupby(key_cols, as_index=False, observed=True).sum(numeric_only=True)
            if partials
            else pd.DataFrame(columns=key_cols + ["revenue", "units_sold", "cogs", "profit"])
        )

        coverage = self._compute_coverage(
            start_ts, end_ts, sales_min_ts=smin, sales_max_ts=smax
        )

        min_rev = 0.0 if min_revenue is None else float(min_revenue)
        out = out[out["revenue"] >= min_rev]
        out["margin_pct"] = np.where(out["revenue"] != 0, out["profit"] / out["revenue"], np.nan)
        out = out.sort_values(["profit", "margin_pct"], ascending=[False, False]).head(int(top_n))

        if product_key == "inventory_id":
            enrich = unit_cost_df[["InventoryId", "Brand", "Description", "Size"]].drop_duplicates("InventoryId")
            out = out.merge(enrich, on="InventoryId", how="left")
        else:
            out = out.rename(columns={"Brand": "Brand", "Description": "Description", "Size": "Size"})

        results = _top_products_to_results(out, product_key)
        meta = ComputationMeta(
            start_date=start_date,
            end_date=end_date,
            include_freight=include_freight,
            subtract_excise=subtract_excise,
            product_key=product_key,
            data_coverage=coverage,
            dataset_version=None,
        )
        return meta, results


    def top_brands_profitability(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        top_n: int,
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        use_purchase_prices_fallback: bool,
    ) -> Tuple[ComputationMeta, list[TopBrandProfitability]]:
        start_ts, end_ts = _parse_date_range(start_date, end_date)
        unit_cost_df = self._unit_cost_by_inventory_id(
            start_date=start_date,
            end_date=end_date,
            include_freight=include_freight,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )
        uc_dict = dict(
            zip(
                unit_cost_df["InventoryId"].to_numpy(),
                unit_cost_df["unit_cost"].to_numpy(),
            )
        )

        partials: List[pd.DataFrame] = []
        smin: Optional[pd.Timestamp] = None
        smax: Optional[pd.Timestamp] = None

        for ch in self._sales_chunks_typed():
            ch = _date_filter(ch, "SalesDate", start_ts, end_ts)
            if ch.empty:
                continue
            mn, mx = ch["SalesDate"].min(), ch["SalesDate"].max()
            smin = mn if smin is None else min(smin, mn)
            smax = mx if smax is None else max(smax, mx)

            revenue = ch["SalesDollars"].copy()
            if subtract_excise and "ExciseTax" in ch.columns:
                revenue = revenue - ch["ExciseTax"].fillna(0.0)
            unit_cost = ch["InventoryId"].map(uc_dict).fillna(0.0)
            ch2 = pd.DataFrame(
                {
                    "Brand": ch["Brand"],
                    "revenue": revenue,
                    "units_sold": ch["SalesQuantity"],
                    "cogs": ch["SalesQuantity"] * unit_cost,
                }
            )
            ch2["profit"] = ch2["revenue"] - ch2["cogs"]
            agg = ch2.groupby("Brand", as_index=False, observed=True).sum(numeric_only=True)
            partials.append(agg)

        out = (
            pd.concat(partials, ignore_index=True).groupby("Brand", as_index=False, observed=True).sum(numeric_only=True)
            if partials
            else pd.DataFrame(columns=["Brand", "revenue", "units_sold", "cogs", "profit"])
        )

        coverage = self._compute_coverage(
            start_ts, end_ts, sales_min_ts=smin, sales_max_ts=smax
        )

        min_rev = 0.0 if min_revenue is None else float(min_revenue)
        out = out[out["revenue"] >= min_rev]
        out["margin_pct"] = np.where(out["revenue"] != 0, out["profit"] / out["revenue"], np.nan)
        out = out.sort_values(["profit", "margin_pct"], ascending=[False, False]).head(int(top_n))

        results = [
            TopBrandProfitability(
                brand=int(r["Brand"]),
                revenue=float(r["revenue"]),
                cogs=float(r["cogs"]),
                profit=float(r["profit"]),
                margin_pct=None if pd.isna(r["margin_pct"]) else float(r["margin_pct"]),
                units_sold=int(r["units_sold"]),
                description=None,
            )
            for r in out.to_dict(orient="records")
        ]

        meta = ComputationMeta(
            start_date=start_date,
            end_date=end_date,
            include_freight=include_freight,
            subtract_excise=subtract_excise,
            product_key=None,
            data_coverage=coverage,
            dataset_version=None,
        )
        return meta, results

    def loss_makers_monthly(
        self,
        level: LossLevel,
        start_date: Optional[str],
        end_date: Optional[str],
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        use_purchase_prices_fallback: bool,
    ) -> Tuple[ComputationMeta, pd.DataFrame]:
        start_ts, end_ts = _parse_date_range(start_date, end_date)
        unit_cost_df = self._unit_cost_by_inventory_id(
            start_date=start_date,
            end_date=end_date,
            include_freight=include_freight,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )
        uc_dict = dict(
            zip(
                unit_cost_df["InventoryId"].to_numpy(),
                unit_cost_df["unit_cost"].to_numpy(),
            )
        )

        if level == "brand":
            key_cols = ["Brand", "month"]
        else:
            key_cols = ["InventoryId", "Brand", "Description", "Size", "month"]

        partials: List[pd.DataFrame] = []
        smin: Optional[pd.Timestamp] = None
        smax: Optional[pd.Timestamp] = None

        for ch in self._sales_chunks_typed():
            ch = _date_filter(ch, "SalesDate", start_ts, end_ts)
            if ch.empty:
                continue
            mn, mx = ch["SalesDate"].min(), ch["SalesDate"].max()
            smin = mn if smin is None else min(smin, mn)
            smax = mx if smax is None else max(smax, mx)

            revenue = ch["SalesDollars"].copy()
            if subtract_excise and "ExciseTax" in ch.columns:
                revenue = revenue - ch["ExciseTax"].fillna(0.0)
            unit_cost = ch["InventoryId"].map(uc_dict).fillna(0.0)
            cogs = ch["SalesQuantity"] * unit_cost
            profit = revenue - cogs
            month_vals = ch["SalesDate"].values.astype("datetime64[M]")
            ch["month"] = pd.to_datetime(month_vals)

            if level == "brand":
                ch2 = pd.DataFrame(
                    {"Brand": ch["Brand"], "month": ch["month"], "revenue": revenue, "profit": profit}
                )
                agg = ch2.groupby(["Brand", "month"], as_index=False, observed=True).sum(numeric_only=True)
            else:
                ch2 = pd.DataFrame(
                    {
                        "InventoryId": ch["InventoryId"],
                        "Brand": ch["Brand"],
                        "Description": ch["Description"],
                        "Size": ch["Size"],
                        "month": ch["month"],
                        "revenue": revenue,
                        "profit": profit,
                    }
                )
                agg = ch2.groupby(
                    ["InventoryId", "Brand", "Description", "Size", "month"],
                    as_index=False,
                    observed=True,
                ).sum(numeric_only=True)
            partials.append(agg)

        coverage = self._compute_coverage(
            start_ts, end_ts, sales_min_ts=smin, sales_max_ts=smax
        )

        meta = ComputationMeta(
            start_date=start_date,
            end_date=end_date,
            include_freight=include_freight,
            subtract_excise=subtract_excise,
            product_key=None,
            data_coverage=coverage,
            dataset_version=None,
        )

        if not partials:
            return meta, pd.DataFrame(columns=key_cols + ["revenue", "profit"])

        df = (
            pd.concat(partials, ignore_index=True)
            .groupby(key_cols, as_index=False, observed=True)
            .sum(numeric_only=True)
        )

        min_rev = 0.0 if min_revenue is None else float(min_revenue)
        df = df[df["revenue"] >= min_rev]
        return meta, df

    def loss_makers_recommendations(
        self,
        level: LossLevel,
        start_date: Optional[str],
        end_date: Optional[str],
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        use_purchase_prices_fallback: bool,
        require_consistency: bool,
        min_bad_months: int,
    ) -> Tuple[ComputationMeta, list[LossMakerRecommendation]]:
        meta, monthly = self.loss_makers_monthly(
            level=level,
            start_date=start_date,
            end_date=end_date,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )
        if monthly.empty:
            return meta, []

        entity_col = "Brand" if level == "brand" else "InventoryId"
        monthly["is_bad"] = monthly["profit"] < 0

        if require_consistency:
            bad_counts = monthly[monthly["is_bad"]].groupby(entity_col, as_index=False).agg(bad_months=("month","nunique"))
            bad_counts = bad_counts[bad_counts["bad_months"] >= int(min_bad_months)]
            selected = monthly.merge(bad_counts[[entity_col,"bad_months"]], on=entity_col, how="inner")
        else:
            bad_counts = monthly[monthly["is_bad"]].groupby(entity_col, as_index=False).agg(bad_months=("month","nunique"))
            selected = monthly.merge(bad_counts[[entity_col,"bad_months"]], on=entity_col, how="left")
            selected["bad_months"] = selected["bad_months"].fillna(0).astype(int)

        totals = selected.groupby(entity_col, as_index=False).agg(
            revenue=("revenue","sum"),
            profit=("profit","sum"),
            bad_months=("bad_months","max"),
        )
        totals["margin_pct"] = np.where(totals["revenue"] != 0, totals["profit"] / totals["revenue"], np.nan)
        totals = totals[(totals["profit"] < 0) | (totals["margin_pct"] < 0)].sort_values(["profit","margin_pct"], ascending=[True, True])

        if level == "product":
            enrich = monthly.groupby("InventoryId", as_index=False).agg(
                Brand=("Brand","first"),
                Description=("Description","first"),
                Size=("Size","first"),
            )
            totals = totals.merge(enrich, on="InventoryId", how="left")

        recs: list[LossMakerRecommendation] = []
        for r in totals.to_dict(orient="records"):
            profit = float(r["profit"])
            margin = None if pd.isna(r["margin_pct"]) else float(r["margin_pct"])
            bad_months = int(r.get("bad_months", 0))

            reason_parts = ["negative profit" if profit < 0 else "negative margin"]
            if require_consistency:
                reason_parts.append(f"losses in {bad_months} months (>= {min_bad_months})")
            else:
                reason_parts.append(f"loss months observed: {bad_months}")

            recs.append(
                LossMakerRecommendation(
                    id=str(r[entity_col]),
                    profit=profit,
                    margin_pct=margin,
                    bad_months=bad_months,
                    reason="; ".join(reason_parts),
                    brand=int(r["Brand"]) if "Brand" in r and not pd.isna(r["Brand"]) else None,
                    description=str(r["Description"]) if "Description" in r and r["Description"] is not None else None,
                    size=str(r["Size"]) if "Size" in r and r["Size"] is not None else None,
                )
            )

        return meta, recs