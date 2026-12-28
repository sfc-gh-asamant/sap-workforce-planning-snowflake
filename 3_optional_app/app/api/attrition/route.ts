import { NextResponse } from "next/server";
import { query } from "@/lib/snowflake";

export async function GET() {
  try {
    const [riskDistribution, byDivision] = await Promise.all([
      query<{ RISK_CATEGORY: string; COUNT: number }>(`
        SELECT RISK_CATEGORY, COUNT(*) as COUNT
        FROM ATTRITION_RISK
        GROUP BY RISK_CATEGORY
        ORDER BY COUNT DESC
      `),
      query<{ DIVISION: string; AVG_RISK: number; HIGH_RISK_COUNT: number }>(`
        SELECT r.STEXT as DIVISION, ROUND(AVG(ar.RISK_SCORE), 2) as AVG_RISK,
          SUM(CASE WHEN ar.RISK_CATEGORY = 'High' THEN 1 ELSE 0 END) as HIGH_RISK_COUNT
        FROM ATTRITION_RISK ar
        JOIN PA0001 pa1 ON ar.PERNR = pa1.PERNR
        JOIN HRP1001 rel ON pa1.ORGEH = rel.OBJID AND rel.RSIGN = 'A' AND rel.RELAT = '002'
        JOIN HRP1000 r ON rel.SOBID = r.OBJID AND r.OTYPE = 'O'
        WHERE r.STEXT IN ('MedSurg','Cardiology','Neuromodulation','Endoscopy','Rhythm Management','Interventional Cardiology','Peripheral Interventions','Corporate')
        GROUP BY r.STEXT
        ORDER BY AVG_RISK DESC
      `),
    ]);
    return NextResponse.json({ riskDistribution, byDivision });
  } catch (error) {
    console.error("[attrition]", (error as Error).message);
    return NextResponse.json({ error: (error as Error).message }, { status: 500 });
  }
}
