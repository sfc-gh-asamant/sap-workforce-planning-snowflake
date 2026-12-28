import { NextResponse } from "next/server";
import { query } from "@/lib/snowflake";

export async function GET() {
  try {
    const [pipeline, byDivision] = await Promise.all([
      query<{ STATUS: string; COUNT: number }>(`
        SELECT STATUS, COUNT(*) as COUNT
        FROM HRCM_REQUISITION
        GROUP BY STATUS
        ORDER BY COUNT DESC
      `),
      query<{ DIVISION: string; OPEN_REQS: number; AVG_DAYS_OPEN: number; PIPELINE_CANDIDATES: number }>(`
        SELECT DIVISION,
          COUNT(*) as OPEN_REQS,
          ROUND(AVG(DAYS_OPEN), 0) as AVG_DAYS_OPEN,
          SUM(PIPELINE_CANDIDATES) as PIPELINE_CANDIDATES
        FROM HRCM_REQUISITION
        WHERE STATUS = 'Open'
        GROUP BY DIVISION
        ORDER BY OPEN_REQS DESC
      `),
    ]);
    const totalOpen = byDivision.reduce((sum, d) => sum + d.OPEN_REQS, 0);
    return NextResponse.json({ pipeline, byDivision, totalOpen });
  } catch (error) {
    console.error("[recruiting]", (error as Error).message);
    return NextResponse.json({ error: (error as Error).message }, { status: 500 });
  }
}
