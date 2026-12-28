"use client";

import { useState, useEffect, useMemo } from "react";
import { Users, TrendingDown, DollarSign, Briefcase, MapPin, Database, Code } from "lucide-react";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, LineChart, Line, CartesianGrid, Legend,
} from "recharts";
import type { ChatResult } from "@/app/page";

const COLORS = ["#003c71", "#0153cc", "#00becc", "#8800cc", "#3485fe", "#005f66", "#bb33ff", "#660099"];

const LOCATION_NAMES: Record<string, string> = {
  MARL: "Marlborough, MA",
  MGRV: "Maple Grove, MN",
  ARDN: "Arden Hills, MN",
  VALE: "Valencia, CA",
  SPEN: "Spencer, IN",
  COVI: "Covington, GA",
  FREM: "Fremont, CA",
  DALS: "Dallas, TX",
  MIAM: "Miami, FL",
  CHGO: "Chicago, IL",
  DENV: "Denver, CO",
  QUCY: "Quincy, MA",
  NATK: "Natick, MA",
  ATLA: "Atlanta, GA",
  HTFD: "Hartford, CT",
};

function MetricCard({ title, value, change, icon, iconBg }: {
  title: string;
  value: string | number;
  change?: string;
  icon: React.ReactNode;
  iconBg: string;
}) {
  return (
    <div className="metric-card">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs font-medium text-muted-foreground">{title}</p>
          <p className="text-[28px] font-bold text-[#003c71] mt-1 tracking-tight">
            {typeof value === "number" ? value.toLocaleString() : value}
          </p>
          {change && <p className="text-[11px] text-muted-foreground mt-1">{change}</p>}
        </div>
        <div className={`w-11 h-11 rounded-xl flex items-center justify-center ${iconBg}`}>
          {icon}
        </div>
      </div>
    </div>
  );
}

function isGeoData(columns: string[]): boolean {
  const geoKeywords = ["LOCATION", "WERKS", "CITY", "REGION", "SITE", "PLANT"];
  return columns.some((c) => geoKeywords.includes(c.toUpperCase()));
}

function getLocationColumn(columns: string[]): string | null {
  const geoKeywords = ["LOCATION", "WERKS", "CITY", "REGION", "SITE", "PLANT"];
  return columns.find((c) => geoKeywords.includes(c.toUpperCase())) || null;
}

function getNumericColumns(columns: string[], data: Record<string, unknown>[]): string[] {
  if (!data.length) return [];
  return columns.filter((c) => typeof data[0][c] === "number");
}

function extractTablesFromSql(sql: string): string[] {
  const matches = sql.match(/(?:FROM|JOIN)\s+([\w.]+)/gi) || [];
  return [...new Set(matches.map((m) => m.replace(/^(FROM|JOIN)\s+/i, "").trim()))];
}

function DynamicChart({ result }: { result: ChatResult }) {
  const { data, columns, question } = result;
  if (!data || !columns || data.length === 0) return null;

  const locCol = getLocationColumn(columns);
  const numCols = getNumericColumns(columns, data);
  const isGeo = isGeoData(columns);

  if (isGeo && locCol && numCols.length > 0) {
    const geoData = data.map((row) => {
      const code = String(row[locCol]).toUpperCase();
      return {
        name: LOCATION_NAMES[code] || String(row[locCol]),
        value: Number(row[numCols[0]]) || 0,
      };
    }).sort((a, b) => b.value - a.value);

    const maxVal = geoData[0]?.value || 1;

    return (
      <div className="bg-white border border-border rounded-xl p-6 animate-fade-in">
        <h3 className="font-semibold text-[15px] text-[#003c71]">{question}</h3>
        <p className="text-[11px] text-muted-foreground mt-0.5 mb-5">{geoData.length} locations</p>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          <div className="space-y-3">
            {geoData.slice(0, 10).map((loc, i) => (
              <div key={i}>
                <div className="flex items-center justify-between mb-1">
                  <div className="flex items-center gap-2">
                    <MapPin className="w-3.5 h-3.5" style={{ color: COLORS[i % COLORS.length] }} />
                    <span className="text-[13px] font-medium">{loc.name}</span>
                  </div>
                  <span className="text-[13px] font-bold text-[#003c71]">
                    {loc.value.toLocaleString()}
                  </span>
                </div>
                <div className="w-full bg-[#f0f2f5] rounded-full h-2">
                  <div
                    className="h-2 rounded-full transition-all duration-500"
                    style={{ width: `${(loc.value / maxVal) * 100}%`, backgroundColor: COLORS[i % COLORS.length] }}
                  />
                </div>
              </div>
            ))}
          </div>
          <ResponsiveContainer width="100%" height={Math.max(220, geoData.slice(0, 10).length * 26)}>
            <BarChart data={geoData.slice(0, 10)} layout="vertical" margin={{ top: 0, right: 20, bottom: 0, left: 0 }}>
              <XAxis type="number" tick={{ fontSize: 11 }} tickFormatter={(v) => v.toLocaleString()} />
              <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={130} />
              <Tooltip formatter={(v: number) => v.toLocaleString()} />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {geoData.slice(0, 10).map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    );
  }

  if (numCols.length > 0 && columns.length >= 2) {
    const categoryCol = columns.find((c) => !numCols.includes(c)) || columns[0];
    const chartData = data.slice(0, 15);

    if (data.length <= 5 && numCols.length === 1) {
      return (
        <div className="bg-white border border-border rounded-xl p-6 animate-fade-in">
          <h3 className="font-semibold text-[15px] text-[#003c71]">{question}</h3>
          <p className="text-[11px] text-muted-foreground mt-0.5 mb-4">{data.length} categories</p>
          <ResponsiveContainer width="100%" height={240}>
            <PieChart>
              <Pie data={chartData} dataKey={numCols[0]} nameKey={categoryCol} cx="50%" cy="50%" outerRadius={90} innerRadius={50} label={({ [categoryCol]: name, [numCols[0]]: val }) => `${name}: ${Number(val).toLocaleString()}`} labelLine={false}>
                {chartData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
              </Pie>
              <Tooltip formatter={(v: number) => v.toLocaleString()} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      );
    }

    return (
      <div className="bg-white border border-border rounded-xl p-6 animate-fade-in">
        <h3 className="font-semibold text-[15px] text-[#003c71]">{question}</h3>
        <p className="text-[11px] text-muted-foreground mt-0.5 mb-4">{data.length} records</p>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.2} />
            <XAxis dataKey={categoryCol} tick={{ fontSize: 10 }} angle={-15} textAnchor="end" height={50} />
            <YAxis tick={{ fontSize: 10 }} tickFormatter={(v) => v >= 1000 ? `${(v/1000).toFixed(0)}K` : v} />
            <Tooltip formatter={(v: number) => v.toLocaleString()} />
            {numCols.slice(0, 3).map((col, i) => (
              <Bar key={col} dataKey={col} fill={COLORS[i % COLORS.length]} radius={[4, 4, 0, 0]} name={col.replace(/_/g, " ")} />
            ))}
            {numCols.length > 1 && <Legend wrapperStyle={{ fontSize: 11 }} />}
          </BarChart>
        </ResponsiveContainer>
      </div>
    );
  }

  return (
    <div className="bg-white border border-border rounded-xl p-6 animate-fade-in">
      <h3 className="font-semibold text-[15px] text-[#003c71]">{question}</h3>
      <p className="text-[11px] text-muted-foreground mt-0.5 mb-4">{data.length} records</p>
      <div className="overflow-x-auto rounded-lg border border-border">
        <table className="w-full text-[12px]">
          <thead>
            <tr className="bg-[#f7f8fa] border-b border-border">
              {columns.map((col) => <th key={col} className="px-4 py-2.5 text-left font-semibold text-[#003c71]">{col.replace(/_/g, " ")}</th>)}
            </tr>
          </thead>
          <tbody>
            {data.slice(0, 10).map((row, i) => (
              <tr key={i} className="border-t border-border/60 hover:bg-[#f7f8fa] transition-colors">
                {columns.map((col) => (
                  <td key={col} className="px-4 py-2.5">
                    {row[col] === null ? "—" : typeof row[col] === "number" ? Number(row[col]).toLocaleString() : String(row[col])}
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

interface DashboardViewProps {
  chatResults?: ChatResult[];
}

export function DashboardView({ chatResults = [] }: DashboardViewProps) {
  const [headcount, setHeadcount] = useState<any>(null);
  const [attrition, setAttrition] = useState<any>(null);
  const [compensation, setCompensation] = useState<any>(null);
  const [recruiting, setRecruiting] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetch("/api/headcount").then((r) => r.json()),
      fetch("/api/attrition").then((r) => r.json()),
      fetch("/api/compensation").then((r) => r.json()),
      fetch("/api/recruiting").then((r) => r.json()),
    ]).then(([h, a, c, r]) => {
      if (h.error) setError(h.error);
      setHeadcount(h);
      setAttrition(a);
      setCompensation(c);
      setRecruiting(r);
      setLoading(false);
    }).catch((e) => { setError(e.message); setLoading(false); });
  }, []);

  const allCitations = useMemo(() => {
    const citations: { sql: string; tables: string[]; question: string; timestamp: number }[] = [];
    for (const r of chatResults) {
      if (r.sql) {
        citations.push({ sql: r.sql, tables: extractTablesFromSql(r.sql), question: r.question, timestamp: r.timestamp });
      }
    }
    return citations;
  }, [chatResults]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <div className="w-12 h-12 rounded-xl bg-[#003c71] flex items-center justify-center mx-auto mb-4 shadow-lg shadow-[#003c71]/15">
            <Users className="w-6 h-6 text-white" />
          </div>
          <p className="text-sm text-muted-foreground">Loading workforce data...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center p-8 bg-white rounded-xl border border-border max-w-md shadow-sm">
          <p className="text-[#c41e3a] font-semibold">Unable to connect</p>
          <p className="text-sm text-muted-foreground mt-2">{error}</p>
        </div>
      </div>
    );
  }

  const highRiskCount = attrition?.riskDistribution?.find((r: any) => r.RISK_CATEGORY === "High")?.COUNT || 0;
  const avgSalary = compensation?.byLevel?.[0]
    ? Math.round(compensation.byLevel.reduce((s: number, l: any) => s + l.AVG_SALARY * l.COUNT, 0) / compensation.byLevel.reduce((s: number, l: any) => s + l.COUNT, 0))
    : 0;

  return (
    <div className="p-8 space-y-8 max-w-[1400px] mx-auto">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
        <MetricCard
          title="Total Headcount"
          value={headcount?.totalHeadcount || 0}
          change="Active employees"
          icon={<Users className="w-5 h-5 text-white" />}
          iconBg="bg-[#003c71]"
        />
        <MetricCard
          title="High Attrition Risk"
          value={highRiskCount}
          change="Employees flagged"
          icon={<TrendingDown className="w-5 h-5 text-white" />}
          iconBg="bg-[#c41e3a]"
        />
        <MetricCard
          title="Open Positions"
          value={recruiting?.totalOpen || 0}
          change="Active requisitions"
          icon={<Briefcase className="w-5 h-5 text-white" />}
          iconBg="bg-[#0153cc]"
        />
        <MetricCard
          title="Avg. Compensation"
          value={avgSalary ? `$${avgSalary.toLocaleString()}` : "—"}
          change="All levels blended"
          icon={<DollarSign className="w-5 h-5 text-white" />}
          iconBg="bg-[#0d8a72]"
        />
      </div>

      {chatResults.length > 0 && (
        <div className="space-y-5">
          <div className="flex items-center gap-3">
            <div className="h-px flex-1 bg-gradient-to-r from-[#003c71]/20 to-transparent" />
            <span className="text-[11px] font-semibold text-[#003c71] uppercase tracking-wider">Your Questions</span>
            <div className="h-px flex-1 bg-gradient-to-l from-[#003c71]/20 to-transparent" />
          </div>
          {chatResults.map((result, i) => (
            <DynamicChart key={result.timestamp || i} result={result} />
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white border border-border rounded-xl p-6">
          <h3 className="font-semibold text-[15px] text-[#003c71] mb-5">Headcount by Division</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={headcount?.byDivision?.slice(0, 8)}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis dataKey="DIVISION" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" height={65} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v: number) => v.toLocaleString()} />
              <Bar dataKey="COUNT" radius={[4, 4, 0, 0]} name="Employees">
                {headcount?.byDivision?.slice(0, 8).map((_: any, i: number) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-border rounded-xl p-6">
          <h3 className="font-semibold text-[15px] text-[#003c71] mb-5">Hiring vs. Separations</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={headcount?.trend}>
              <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
              <XAxis dataKey="MONTH" tick={{ fontSize: 10 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line type="monotone" dataKey="HIRES" stroke="#0d8a72" strokeWidth={2.5} dot={false} name="Hires" />
              <Line type="monotone" dataKey="TERMS" stroke="#c41e3a" strokeWidth={2.5} dot={false} name="Separations" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="bg-white border border-border rounded-xl p-6">
          <h3 className="font-semibold text-[15px] text-[#003c71] mb-5">Attrition Risk</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie data={attrition?.riskDistribution} dataKey="COUNT" nameKey="RISK_CATEGORY" cx="50%" cy="50%" outerRadius={85} innerRadius={50} label={({ RISK_CATEGORY, COUNT }: any) => `${RISK_CATEGORY}: ${COUNT}`} labelLine={false}>
                {attrition?.riskDistribution?.map((_: any, i: number) => (
                  <Cell key={i} fill={i === 0 ? "#c41e3a" : i === 1 ? "#d97706" : "#0d8a72"} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-border rounded-xl p-6">
          <h3 className="font-semibold text-[15px] text-[#003c71] mb-5">Compensation by Level</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={compensation?.byLevel} layout="vertical">
              <XAxis type="number" tick={{ fontSize: 10 }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}K`} />
              <YAxis type="category" dataKey="JOB_LEVEL" tick={{ fontSize: 10 }} width={90} />
              <Tooltip formatter={(v: number) => `$${v.toLocaleString()}`} />
              <Bar dataKey="AVG_SALARY" radius={[0, 4, 4, 0]} name="Avg Salary">
                {compensation?.byLevel?.map((_: any, i: number) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-border rounded-xl p-6">
          <h3 className="font-semibold text-[15px] text-[#003c71] mb-5">Top Locations</h3>
          <div className="space-y-3">
            {headcount?.byLocation?.slice(0, 8).map((loc: any, i: number) => (
              <div key={i} className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <div className="w-2 h-2 rounded-full" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                  <span className="text-[12px] font-medium">{LOCATION_NAMES[loc.LOCATION] || loc.LOCATION}</span>
                </div>
                <span className="text-[12px] font-bold text-[#003c71]">{loc.COUNT.toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {allCitations.length > 0 && (
        <div className="border-t border-border pt-6">
          <div className="flex items-center gap-2 mb-4">
            <Database className="w-3.5 h-3.5 text-muted-foreground" />
            <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider">Data Sources</span>
          </div>
          <div className="space-y-2.5">
            {allCitations.map((c, i) => (
              <div key={i} className="bg-white border border-border rounded-lg p-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1 min-w-0">
                    <p className="text-[12px] font-medium text-[#003c71]">{c.question}</p>
                    <div className="flex items-center gap-2 mt-2 flex-wrap">
                      {c.tables.map((t) => (
                        <span key={t} className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-[#f0f2f5] text-[10px] font-medium text-muted-foreground border border-border">
                          {t.split(".").pop()}
                        </span>
                      ))}
                    </div>
                  </div>
                  <span className="text-[10px] text-muted-foreground whitespace-nowrap">
                    {new Date(c.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </span>
                </div>
                <details className="mt-2.5">
                  <summary className="text-[10px] text-muted-foreground cursor-pointer hover:text-[#0153cc] flex items-center gap-1">
                    <Code className="w-3 h-3" /> SQL Query
                  </summary>
                  <pre className="mt-2 p-3 bg-[#f7f8fa] rounded-lg text-[10px] overflow-x-auto border border-border leading-relaxed font-mono text-muted-foreground">
                    {c.sql}
                  </pre>
                </details>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
