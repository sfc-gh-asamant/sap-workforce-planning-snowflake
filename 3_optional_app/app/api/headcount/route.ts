import { NextResponse } from "next/server";
import { query } from "@/lib/snowflake";

export async function GET() {
  try {
    const [byDivision, byLocation, trend] = await Promise.all([
      query<{ DIVISION: string; COUNT: number }>(`
        SELECT div.STEXT as DIVISION, COUNT(DISTINCT pa1.PERNR) as COUNT
        FROM PA0001 pa1
        JOIN HRP1001 rel ON pa1.ORGEH = rel.OBJID AND rel.RSIGN = 'A' AND rel.RELAT = '002'
        JOIN HRP1000 div ON rel.SOBID = div.OBJID AND div.OTYPE = 'O'
        WHERE div.STEXT IN ('MedSurg','Cardiology','Neuromodulation','Endoscopy','Rhythm Management','Interventional Cardiology','Peripheral Interventions','Corporate')
        GROUP BY div.STEXT
        ORDER BY COUNT DESC
      `),
      query<{ LOCATION: string; COUNT: number }>(`
        SELECT WERKS as LOCATION, COUNT(DISTINCT PERNR) as COUNT
        FROM PA0001
        GROUP BY WERKS
        ORDER BY COUNT DESC
      `),
      query<{ MONTH: string; HIRES: number; TERMS: number }>(`
        -- trailing 12 months of the data (it ends 2026-03), not of the wall clock
        WITH moves AS (
          SELECT BEGDA, ACTION_TEXT FROM PA0000
          WHERE ACTION_TEXT IN ('Hire','Voluntary Termination','Involuntary Termination','Retirement')
        )
        SELECT TO_CHAR(BEGDA, 'YYYY-MM') as MONTH,
          SUM(CASE WHEN ACTION_TEXT = 'Hire' THEN 1 ELSE 0 END) as HIRES,
          SUM(CASE WHEN ACTION_TEXT <> 'Hire' THEN 1 ELSE 0 END) as TERMS
        FROM moves
        WHERE BEGDA > (SELECT DATEADD(month, -12, MAX(BEGDA)) FROM moves)
        GROUP BY TO_CHAR(BEGDA, 'YYYY-MM')
        ORDER BY MONTH
      `),
    ]);
    const totalHeadcount = byLocation.reduce((sum, d) => sum + d.COUNT, 0);
    return NextResponse.json({ byDivision, byLocation, trend, totalHeadcount });
  } catch (error) {
    console.error("[headcount]", (error as Error).message);
    return NextResponse.json({ error: (error as Error).message }, { status: 500 });
  }
}
