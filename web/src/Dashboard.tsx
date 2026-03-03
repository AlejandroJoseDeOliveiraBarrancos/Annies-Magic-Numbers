import React, { useEffect, useMemo, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";


type XYPoint = { x: string; y: number };
type Series = { name: string; points: XYPoint[] };
type ChartKind = "line" | "bar" | "histogram";

type Chart = {
  id: string;
  title: string;
  kind: ChartKind;
  x_label: string;
  y_label: string;
  series: Series[];
  meta?: Record<string, unknown>;
};

type DatasetCard = {
  name: string;
  row_count: number | null;
  min_date: string | null;
  max_date: string | null;
  notes: string[];
};

type DatasetsOverviewResponse = {
  start_date: string | null;
  end_date: string | null;
  granularity: string;
  cards: DatasetCard[];
  charts: Chart[];
};

type AnyResponse = { meta?: any; results?: any[] };


import { getStoredToken } from "./SignIn";

function getApiBaseUrl() {
  return (import.meta as any).env?.VITE_API_BASE_URL || "http://localhost:8000";
}

async function apiGet<T>(path: string, params?: Record<string, any>, signal?: AbortSignal): Promise<T> {
  const base = getApiBaseUrl();
  const url = new URL(path, base);

  if (params) {
    Object.entries(params).forEach(([k, v]) => {
      if (v === undefined || v === null || v === "") return;
      url.searchParams.set(k, String(v));
    });
  }

  const token = getStoredToken();
  const headers: Record<string, string> = {};
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(url.toString(), { signal, headers });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}${text ? ` — ${text}` : ""}`);
  }
  return res.json();
}


function cn(...xs: Array<string | false | null | undefined>) {
  return xs.filter(Boolean).join(" ");
}

function toNumber(v: any): number | null {
  if (v === null || v === undefined) return null;
  if (typeof v === "number") return Number.isFinite(v) ? v : null;
  if (typeof v === "string") {
    const cleaned = v.replace(/[$,%\s,]/g, "");
    const n = Number(cleaned);
    return Number.isFinite(n) ? n : null;
  }
  return null;
}

function formatMoney(v: any) {
  const n = toNumber(v);
  if (n === null) return "—";
  return n.toLocaleString(undefined, { style: "currency", currency: "USD", maximumFractionDigits: 0 });
}

function formatInt(v: any) {
  const n = toNumber(v);
  if (n === null) return "—";
  return Math.round(n).toLocaleString();
}

function formatPct(v: any) {
  const n = toNumber(v);
  if (n === null) return "—";
  return `${n.toFixed(1)}%`;
}


function CardShell(props: { className?: string; children: React.ReactNode }) {
  return (
    <div
      className={cn(
        "relative overflow-hidden rounded-2xl border border-white/10 bg-white/5 shadow-[0_10px_40px_rgba(0,0,0,0.25)] backdrop-blur-xl",
        props.className
      )}
    >
      <div className="absolute inset-0 opacity-40 [background:radial-gradient(900px_circle_at_20%_10%,rgba(99,102,241,0.22),transparent_60%),radial-gradient(700px_circle_at_80%_40%,rgba(16,185,129,0.18),transparent_55%),radial-gradient(600px_circle_at_50%_90%,rgba(236,72,153,0.12),transparent_55%)]" />
      <div className="relative">{props.children}</div>
    </div>
  );
}

function Skeleton({ className }: { className?: string }) {
  return (
    <div className={cn("animate-pulse rounded-xl bg-white/10", className)}>
      <div className="h-full w-full opacity-0">.</div>
    </div>
  );
}

function ShimmerLine() {
  return (
    <div className="relative h-2 w-full overflow-hidden rounded-full bg-white/10">
      <div className="absolute inset-0 -translate-x-full animate-[shimmer_1.2s_infinite] bg-gradient-to-r from-transparent via-white/20 to-transparent" />
      <style>{`
        @keyframes shimmer { 100% { transform: translateX(200%); } }
      `}</style>
    </div>
  );
}

function Pill({ children }: { children: React.ReactNode }) {
  return (
    <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-white/80">
      {children}
    </span>
  );
}


function flattenForRecharts(chart: Chart) {
  const byX = new Map<string, Record<string, any>>();
  for (const s of chart.series || []) {
    for (const p of s.points || []) {
      const row = byX.get(p.x) ?? { x: p.x };
      row[s.name] = p.y;
      byX.set(p.x, row);
    }
  }
  return Array.from(byX.values());
}

function ChartCard({ chart }: { chart: Chart }) {
  const data = useMemo(() => flattenForRecharts(chart), [chart]);

  return (
    <CardShell className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="mt-1 text-lg font-semibold text-white">{chart.title}</div>
          <div className="mt-2 flex flex-wrap gap-2">
            <Pill>{chart.x_label}</Pill>
            <Pill>{chart.y_label}</Pill>
          </div>
        </div>
        <Pill>{chart.kind}</Pill>
      </div>

      <div className="mt-4 h-[280px]">
        <ResponsiveContainer width="100%" height="100%">
          {chart.kind === "line" ? (
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="4 6" opacity={0.2} />
              <XAxis dataKey="x" tick={{ fill: "rgba(255,255,255,0.6)", fontSize: 12 }} />
              <YAxis tick={{ fill: "rgba(255,255,255,0.6)", fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  background: "rgba(17, 24, 39, 0.92)",
                  border: "1px solid rgba(255,255,255,0.12)",
                  borderRadius: 12,
                  color: "white",
                }}
              />
              {chart.series.map((s) => (
                <Line key={s.name} type="monotone" dataKey={s.name} strokeWidth={2} dot={false} />
              ))}
            </LineChart>
          ) : (
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="4 6" opacity={0.2} />
              <XAxis dataKey="x" tick={{ fill: "rgba(255,255,255,0.6)", fontSize: 12 }} />
              <YAxis tick={{ fill: "rgba(255,255,255,0.6)", fontSize: 12 }} />
              <Tooltip
                contentStyle={{
                  background: "rgba(17, 24, 39, 0.92)",
                  border: "1px solid rgba(255,255,255,0.12)",
                  borderRadius: 12,
                  color: "white",
                }}
              />
              {chart.series.map((s) => (
                <Bar key={s.name} dataKey={s.name} radius={[10, 10, 0, 0]} />
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
    </CardShell>
  );
}


function PrettyTable(props: {
  columns: Array<{ key: string; label: string; align?: "left" | "right" }>;
  rows: any[];
  loading?: boolean;
  emptyHint?: string;
}) {
  if (props.loading) {
    return (
      <div className="space-y-3">
        <ShimmerLine />
        <Skeleton className="h-10" />
        <Skeleton className="h-10" />
        <Skeleton className="h-10" />
        <Skeleton className="h-10" />
      </div>
    );
  }

  if (!props.rows?.length) {
    return (
      <div className="rounded-xl border border-white/10 bg-white/5 p-6 text-sm text-white/70">
        {props.emptyHint ?? "Nothing to show yet."}
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-xl border border-white/10">
      <div className="max-h-[420px] overflow-auto">
        <table className="w-full table-fixed text-left text-sm">
          <thead className="sticky top-0 z-20">
            <tr className="bg-[#0b0e15]/95 backdrop-blur">
              {props.columns.map((c) => (
                <th
                  key={c.key}
                  className={cn(
                    "px-4 py-3 font-medium text-white/70",
                    "border-b border-white/10",
                    c.align === "right" && "text-right"
                  )}
                >
                  {c.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {props.rows.map((r, idx) => (
              <tr key={idx} className="border-t border-white/10 hover:bg-white/5">
                {props.columns.map((c) => (
                  <td
                    key={c.key}
                    className={cn(
                      "px-4 py-3 text-white/85 align-top",
                      "whitespace-nowrap overflow-hidden text-ellipsis",
                      c.align === "right" && "text-right"
                    )}
                  >
                    {String(r?.[c.key] ?? "—")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}


type Tab = "overview" | "products" | "brands" | "opportunities";

const HIDDEN_CHART_IDS = new Set([
  "top_stores",
  "top_vendors",
  "revenue_by_classification",
  "sales_price_histogram",
]);

type ProfitabilityDashboardProps = {
  onSignOut?: () => void;
};

export default function ProfitabilityDashboard({ onSignOut }: ProfitabilityDashboardProps = {}) {
  const [tab, setTab] = useState<Tab>("overview");

  const [overview, setOverview] = useState<DatasetsOverviewResponse | null>(null);
  const [topProducts, setTopProducts] = useState<AnyResponse | null>(null);
  const [topBrands, setTopBrands] = useState<AnyResponse | null>(null);
  const [lossMakers, setLossMakers] = useState<AnyResponse | null>(null);

  const [loadingOverview, setLoadingOverview] = useState(true);
  const [loadingProducts, setLoadingProducts] = useState(true);
  const [loadingBrands, setLoadingBrands] = useState(true);
  const [loadingLoss, setLoadingLoss] = useState(true);

  const [friendlyError, setFriendlyError] = useState<string>("");

  const abortRef = useRef<AbortController | null>(null);

  const overviewParams = useMemo(
    () => ({
      granularity: "month",
      top_k: 10,
      subtract_excise: false,
    }),
    []
  );

  const profitabilityCommon = useMemo(
    () => ({
      top_n: 10,
      subtract_excise: false,
      include_freight: false,
      min_revenue: 0,
      use_purchase_prices_fallback: true,
    }),
    []
  );

  async function loadEverything() {
    abortRef.current?.abort();
    const ac = new AbortController();
    abortRef.current = ac;

    setFriendlyError("");
    setLoadingOverview(true);
    setLoadingProducts(true);
    setLoadingBrands(true);
    setLoadingLoss(true);

    try {
      const p1 = apiGet<DatasetsOverviewResponse>("/datasets/overview", overviewParams, ac.signal)
        .then((r) => {
          setOverview(r);
          setFriendlyError("");
        })
        .finally(() => setLoadingOverview(false));

      const p2 = apiGet<AnyResponse>(
        "/profitability/top-products",
        { ...profitabilityCommon, product_key: "inventory_id" },
        ac.signal
      )
        .then((r) => {
          setTopProducts(r);
          setFriendlyError("");
        })
        .finally(() => setLoadingProducts(false));

      const p3 = apiGet<AnyResponse>("/profitability/top-brands", profitabilityCommon, ac.signal)
        .then((r) => {
          setTopBrands(r);
          setFriendlyError("");
        })
        .finally(() => setLoadingBrands(false));

      const p4 = apiGet<AnyResponse>(
        "/profitability/loss-makers",
        { ...profitabilityCommon, level: "product", require_consistency: true, min_bad_months: 2 },
        ac.signal
      )
        .then((r) => {
          setLossMakers(r);
          setFriendlyError("");
        })
        .finally(() => setLoadingLoss(false));

      const results = await Promise.allSettled([p1, p2, p3, p4]);

      const allRejected = results.every((x) => x.status === "rejected");
      if (allRejected) {
        setFriendlyError("We couldn’t load your insights right now. Please refresh and try again.");
      }
    } catch (e: any) {
      if (e?.name === "AbortError") return;
      setFriendlyError("We couldn’t load your insights right now. Please refresh and try again.");
      setLoadingOverview(false);
      setLoadingProducts(false);
      setLoadingBrands(false);
      setLoadingLoss(false);
    }
  }

  useEffect(() => {
    loadEverything();
    return () => abortRef.current?.abort();
  }, []);

  const kpis = useMemo(() => {
    const charts = overview?.charts ?? [];
    const byId = new Map(charts.map((c) => [c.id, c]));
    const revenue = byId.get("sales_revenue_timeseries");
    const units = byId.get("sales_units_timeseries");
    const purchases = byId.get("purchases_dollars_timeseries");

    const lastY = (c?: Chart) => {
      const s0 = c?.series?.[0];
      const last = s0?.points?.[s0.points.length - 1];
      return last?.y ?? null;
    };

    return {
      revenue: lastY(revenue),
      units: lastY(units),
      purchases: lastY(purchases),
    };
  }, [overview]);

  const kpiReady =
    kpis.revenue !== null && kpis.units !== null && kpis.purchases !== null;

  const visibleCharts = useMemo(() => {
    const charts = overview?.charts ?? [];
    return charts.filter((c) => !HIDDEN_CHART_IDS.has(c.id));
  }, [overview]);

  const topProductsRows = useMemo(() => {
    const rows = topProducts?.results ?? [];
    return rows.map((r: any) => ({
      name: r.description ?? r.name ?? r.inventory_description ?? r.id ?? "—",
      brand: r.brand_description ?? r.brand ?? "—",
      revenue: formatMoney(r.revenue),
      profit: formatMoney(r.profit),
      margin: formatPct(r.margin_pct ?? r.margin),
    }));
  }, [topProducts]);

  const topBrandsRows = useMemo(() => {
    const rows = topBrands?.results ?? [];
    return rows.map((r: any) => ({
      brand: r.brand_description ?? r.brand ?? "—",
      revenue: formatMoney(r.revenue),
      profit: formatMoney(r.profit),
      margin: formatPct(r.margin_pct ?? r.margin),
    }));
  }, [topBrands]);

  const lossRows = useMemo(() => {
    const rows = lossMakers?.results ?? [];
    return rows.map((r: any) => ({
      item: r.name ?? r.description ?? r.id ?? r.inventory_id ?? "—",
      profit: formatMoney(r.profit),
      margin: formatPct(r.margin_pct ?? r.margin),
      months: r.bad_months ?? r.min_bad_months ?? "—",
      note: r.reason ?? "Needs attention",
    }));
  }, [lossMakers]);

  return (
    <div className="min-h-screen bg-[#06070B] text-white">
      <div className="pointer-events-none fixed inset-0 opacity-70 [background:radial-gradient(900px_circle_at_15%_0%,rgba(99,102,241,0.22),transparent_60%),radial-gradient(900px_circle_at_85%_20%,rgba(16,185,129,0.16),transparent_55%),radial-gradient(900px_circle_at_50%_100%,rgba(236,72,153,0.12),transparent_60%)]" />

      <div className="relative mx-auto max-w-7xl px-5 py-8">
        <motion.div initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}>
          <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
            <div>
              <div className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-1 text-xs text-white/70">
                <span className="h-2 w-2 rounded-full bg-white/40" />
                your store insights
              </div>
              <h1 className="mt-3 text-3xl font-semibold tracking-tight">Performance Overview</h1>
              <p className="mt-2 max-w-2xl text-sm text-white/60">
                A simple view of revenue, purchasing, and what to focus on next.
              </p>
            </div>

            <div className="flex items-center gap-2">
              {onSignOut && (
                <button
                  onClick={onSignOut}
                  className="rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-white/80 hover:bg-white/10"
                >
                  Sign out
                </button>
              )}
              <button
                onClick={loadEverything}
                className="rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-white/80 hover:bg-white/10"
              >
                Refresh
              </button>
            </div>
          </div>
        </motion.div>

        {friendlyError ? (
          <div className="mt-5 rounded-2xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-200">
            {friendlyError}
          </div>
        ) : null}

        <div className="mt-6 flex flex-wrap gap-2">
          {([
            ["overview", "Overview"],
            ["products", "Products"],
            ["brands", "Brands"],
            ["opportunities", "Opportunities"],
          ] as Array<[Tab, string]>).map(([k, label]) => (
            <button
              key={k}
              onClick={() => setTab(k)}
              className={cn(
                "rounded-xl border px-4 py-2 text-sm transition",
                tab === k
                  ? "border-white/20 bg-white/10 text-white"
                  : "border-white/10 bg-white/5 text-white/70 hover:bg-white/10 hover:text-white"
              )}
            >
              {label}
            </button>
          ))}
        </div>

        <AnimatePresence mode="wait">
          {tab === "overview" ? (
            <motion.div
              key="overview"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 12 }}
              transition={{ duration: 0.35 }}
              className="mt-6 space-y-6"
            >
              <div className="grid gap-4 md:grid-cols-3">
                <CardShell className="p-5">
                  <div className="text-xs text-white/60">Latest revenue</div>
                  <div className="mt-2 text-2xl font-semibold">
                    {!kpiReady ? <Skeleton className="h-8 w-40" /> : formatMoney(kpis.revenue)}
                  </div>
                  <div className="mt-3">{!kpiReady ? <ShimmerLine /> : null}</div>
                </CardShell>

                <CardShell className="p-5">
                  <div className="text-xs text-white/60">Latest units sold</div>
                  <div className="mt-2 text-2xl font-semibold">
                    {!kpiReady ? <Skeleton className="h-8 w-32" /> : formatInt(kpis.units)}
                  </div>
                  <div className="mt-3">{!kpiReady ? <ShimmerLine /> : null}</div>
                </CardShell>

                <CardShell className="p-5">
                  <div className="text-xs text-white/60">Latest purchasing</div>
                  <div className="mt-2 text-2xl font-semibold">
                    {!kpiReady ? <Skeleton className="h-8 w-40" /> : formatMoney(kpis.purchases)}
                  </div>
                  <div className="mt-3">{!kpiReady ? <ShimmerLine /> : null}</div>
                </CardShell>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                {loadingOverview ? (
                  Array.from({ length: 2 }).map((_, i) => (
                    <CardShell key={i} className="p-5">
                      <Skeleton className="h-5 w-40" />
                      <div className="mt-4 grid grid-cols-2 gap-3">
                        <Skeleton className="h-14" />
                        <Skeleton className="h-14" />
                        <Skeleton className="h-14" />
                        <Skeleton className="h-14" />
                      </div>
                      <div className="mt-4 space-y-2">
                        <Skeleton className="h-4 w-3/4" />
                        <Skeleton className="h-4 w-2/3" />
                      </div>
                    </CardShell>
                  ))
                ) : (
                  (overview?.cards ?? []).map((c) => (
                    <CardShell key={c.name} className="p-5">
                      <div className="flex items-center justify-between">
                        <div className="text-lg font-semibold capitalize">{c.name}</div>
                        <Pill>{c.row_count ?? "—"} records</Pill>
                      </div>

                      <div className="mt-4 grid grid-cols-2 gap-3">
                        <div className="rounded-xl border border-white/10 bg-white/5 p-3">
                          <div className="text-xs text-white/60">From</div>
                          <div className="mt-1 text-sm text-white/80">{c.min_date ?? "—"}</div>
                        </div>
                        <div className="rounded-xl border border-white/10 bg-white/5 p-3">
                          <div className="text-xs text-white/60">To</div>
                          <div className="mt-1 text-sm text-white/80">{c.max_date ?? "—"}</div>
                        </div>
                        <div className="col-span-2 rounded-xl border border-white/10 bg-white/5 p-3">
                          <div className="text-xs text-white/60">Notes</div>
                          <div className="mt-1 text-sm text-white/80">
                            {c.notes?.length ? c.notes.join(" • ") : "All good."}
                          </div>
                        </div>
                      </div>
                    </CardShell>
                  ))
                )}
              </div>

              <div className="grid gap-4 lg:grid-cols-2">
                {loadingOverview
                  ? Array.from({ length: 4 }).map((_, i) => (
                      <CardShell key={i} className="p-5">
                        <Skeleton className="h-6 w-56" />
                        <Skeleton className="mt-3 h-4 w-40" />
                        <div className="mt-5">
                          <Skeleton className="h-[280px]" />
                        </div>
                      </CardShell>
                    ))
                  : visibleCharts.map((ch) => (
                      <motion.div
                        key={ch.id}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.25 }}
                      >
                        <ChartCard chart={ch} />
                      </motion.div>
                    ))}
              </div>
            </motion.div>
          ) : null}

          {tab === "products" ? (
            <motion.div
              key="products"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 12 }}
              transition={{ duration: 0.35 }}
              className="mt-6"
            >
              <CardShell className="p-5">
                <div className="text-lg font-semibold">Top products</div>
                <div className="mt-1 text-sm text-white/60">Your best performers by profit and margin.</div>
                <div className="mt-4">
                  <PrettyTable
                    loading={loadingProducts}
                    emptyHint="No product insights yet."
                    columns={[
                      { key: "name", label: "Product" },
                      { key: "brand", label: "Brand" },
                      { key: "revenue", label: "Revenue", align: "right" },
                      { key: "profit", label: "Profit", align: "right" },
                      { key: "margin", label: "Margin", align: "right" },
                    ]}
                    rows={topProductsRows}
                  />
                </div>
              </CardShell>
            </motion.div>
          ) : null}

          {tab === "brands" ? (
            <motion.div
              key="brands"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 12 }}
              transition={{ duration: 0.35 }}
              className="mt-6"
            >
              <CardShell className="p-5">
                <div className="text-lg font-semibold">Top brands</div>
                <div className="mt-1 text-sm text-white/60">Which brands contribute most to your results.</div>
                <div className="mt-4">
                  <PrettyTable
                    loading={loadingBrands}
                    emptyHint="No brand insights yet."
                    columns={[
                      { key: "brand", label: "Brand" },
                      { key: "revenue", label: "Revenue", align: "right" },
                      { key: "profit", label: "Profit", align: "right" },
                      { key: "margin", label: "Margin", align: "right" },
                    ]}
                    rows={topBrandsRows}
                  />
                </div>
              </CardShell>
            </motion.div>
          ) : null}

          {tab === "opportunities" ? (
            <motion.div
              key="opportunities"
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 12 }}
              transition={{ duration: 0.35 }}
              className="mt-6"
            >
              <CardShell className="p-5">
                <div className="text-lg font-semibold">Opportunities</div>
                <div className="mt-1 text-sm text-white/60">Items that may be costing you money.</div>
                <div className="mt-4">
                  <PrettyTable
                    loading={loadingLoss}
                    emptyHint="No opportunities found."
                    columns={[
                      { key: "item", label: "Item" },
                      { key: "profit", label: "Profit", align: "right" },
                      { key: "margin", label: "Margin", align: "right" },
                      { key: "months", label: "Bad months", align: "right" },
                      { key: "note", label: "Note" },
                    ]}
                    rows={lossRows}
                  />
                </div>
              </CardShell>
            </motion.div>
          ) : null}
        </AnimatePresence>
      </div>
    </div>
  );
}