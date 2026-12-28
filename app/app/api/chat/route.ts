import { NextRequest, NextResponse } from "next/server";
import { cortexAnalyst } from "@/lib/snowflake";

export async function POST(request: NextRequest) {
  try {
    const { question } = await request.json();
    if (!question) {
      return NextResponse.json({ error: "Question is required" }, { status: 400 });
    }
    const result = await cortexAnalyst(question);
    if (result.error) {
      return NextResponse.json({ error: result.error }, { status: 500 });
    }
    return NextResponse.json({
      sql: result.sql,
      answer: result.answer,
      data: result.data,
      columns: result.columns,
      suggestions: result.suggestions,
    });
  } catch (error) {
    return NextResponse.json({ error: (error as Error).message }, { status: 500 });
  }
}

export async function GET() {
  const suggestions = [
    "What's our total headcount by division?",
    "Which locations have the highest attrition risk?",
    "How does average compensation compare across job levels?",
    "How many open positions do we have right now?",
    "Show me headcount by location",
    "What's our hiring vs. termination trend this year?",
  ];
  return NextResponse.json({ suggestions });
}
