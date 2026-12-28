import { NextResponse } from "next/server";
import { query } from "@/lib/snowflake";

export async function GET() {
  try {
    const [byLocation, distribution] = await Promise.all([
      query<{ LOCATION: string; AVG_SALARY: number; COUNT: number }>(`
        SELECT pa1.WERKS as LOCATION, ROUND(AVG(pa8.ANSAL), 0) as AVG_SALARY, COUNT(*) as COUNT
        FROM PA0008 pa8
        JOIN PA0001 pa1 ON pa8.PERNR = pa1.PERNR
        GROUP BY pa1.WERKS
        ORDER BY AVG_SALARY DESC
      `),
      query<{ BAND: string; COUNT: number }>(`
        SELECT CASE
          WHEN pa8.ANSAL < 60000 THEN '<60K'
          WHEN pa8.ANSAL < 90000 THEN '60-90K'
          WHEN pa8.ANSAL < 120000 THEN '90-120K'
          WHEN pa8.ANSAL < 160000 THEN '120-160K'
          WHEN pa8.ANSAL < 200000 THEN '160-200K'
          ELSE '200K+'
        END as BAND, COUNT(*) as COUNT
        FROM PA0008 pa8
        GROUP BY BAND
        ORDER BY MIN(pa8.ANSAL)
      `),
    ]);
    return NextResponse.json({ byLevel: byLocation, byLocation, distribution });
  } catch (error) {
    console.error("[compensation]", (error as Error).message);
    return NextResponse.json({ error: (error as Error).message }, { status: 500 });
  }
}
