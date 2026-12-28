import snowflake from "snowflake-sdk";
import fs from "fs";

snowflake.configure({ logLevel: "ERROR" });

let connection: snowflake.Connection | null = null;

function requireEnv(name: string): string {
  const v = process.env[name];
  if (!v) throw new Error(`${name} is not set. Copy app/.env.example to app/.env.local and fill it in.`);
  return v;
}

const SPCS_TOKEN_PATH = "/snowflake/session/token";

// Inside Snowpark Container Services, Snowflake mounts a short-lived OAuth token here.
function readSpcsToken(): string | null {
  try {
    return fs.existsSync(SPCS_TOKEN_PATH) ? fs.readFileSync(SPCS_TOKEN_PATH, "utf8").trim() : null;
  } catch {
    return null;
  }
}

function getConfig(): snowflake.ConnectionOptions {
  const spcsToken = readSpcsToken();

  const base = {
    account: requireEnv("SNOWFLAKE_ACCOUNT"),
    warehouse: process.env.SNOWFLAKE_WAREHOUSE || "WORKFORCE_PLANNING_WH",
    database: process.env.SNOWFLAKE_DATABASE || "WORKFORCE_PLANNING",
    schema: process.env.SNOWFLAKE_SCHEMA || "DEMO",
  };

  if (spcsToken) {
    return { ...base, host: process.env.SNOWFLAKE_HOST, token: spcsToken, authenticator: "oauth" };
  }

  return {
    ...base,
    username: requireEnv("SNOWFLAKE_USER"),
    password: requireEnv("SNOWFLAKE_PAT"),
  };
}

async function getConnection(): Promise<snowflake.Connection> {
  if (connection) return connection;

  const conn = snowflake.createConnection(getConfig());
  await new Promise<void>((resolve, reject) => {
    conn.connect((err) => {
      if (err) reject(err);
      else resolve();
    });
  });
  connection = conn;
  return connection;
}

export async function query<T>(sql: string, retries = 1): Promise<T[]> {
  try {
    const conn = await getConnection();
    return await new Promise<T[]>((resolve, reject) => {
      conn.execute({
        sqlText: sql,
        complete: (err, _stmt, rows) => {
          if (err) reject(err);
          else resolve((rows || []) as T[]);
        },
      });
    });
  } catch (err) {
    const error = err as { message?: string; code?: number };
    if (retries > 0 && (error.message?.includes("terminated") || error.code === 407002)) {
      connection = null;
      return query(sql, retries - 1);
    }
    throw err;
  }
}

export async function cortexAnalyst(question: string): Promise<{
  sql?: string;
  answer?: string;
  data?: Record<string, unknown>[];
  columns?: string[];
  suggestions?: string[];
  error?: string;
}> {
  try {
    const spcsToken = readSpcsToken();
    const pat = process.env.SNOWFLAKE_PAT;
    if (!spcsToken && !pat) {
      return { error: "SNOWFLAKE_PAT not configured" };
    }

    const host = process.env.SNOWFLAKE_HOST || `${requireEnv("SNOWFLAKE_ACCOUNT")}.snowflakecomputing.com`;
    const url = `https://${host}/api/v2/cortex/analyst/message`;

    const body = {
      messages: [
        {
          role: "user",
          content: [{ type: "text", text: question }],
        },
      ],
      semantic_view:
        process.env.SNOWFLAKE_SEMANTIC_VIEW ||
        `${process.env.SNOWFLAKE_DATABASE || "WORKFORCE_PLANNING"}.${process.env.SNOWFLAKE_SCHEMA || "DEMO"}.WORKFORCE_PLANNING_SV`,
    };

    const response = await fetch(url, {
      method: "POST",
      headers: {
        "Authorization": `Bearer ${spcsToken ?? pat}`,
        "Content-Type": "application/json",
        "X-Snowflake-Authorization-Token-Type": spcsToken ? "OAUTH" : "PROGRAMMATIC_ACCESS_TOKEN",
      },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      const errText = await response.text();
      return { error: `Cortex Analyst API error (${response.status}): ${errText}` };
    }

    const result = await response.json();
    const message = result.message;

    if (!message || !message.content) {
      return { error: "No response from Cortex Analyst" };
    }

    let sqlText = "";
    let answerText = "";
    let suggestions: string[] = [];

    for (const block of message.content) {
      if (block.type === "sql") sqlText = block.statement;
      else if (block.type === "text") answerText += (answerText ? "\n" : "") + block.text;
      else if (block.type === "suggestions") suggestions = block.suggestions || [];
    }

    if (sqlText) {
      const data = await query<Record<string, unknown>>(sqlText);
      const columns = data.length > 0 ? Object.keys(data[0]) : [];
      return { sql: sqlText, answer: answerText, data: data.slice(0, 200), columns };
    }

    if (suggestions.length > 0) {
      return { answer: answerText, suggestions };
    }

    return { answer: answerText };
  } catch (err) {
    return { error: (err as Error).message };
  }
}
