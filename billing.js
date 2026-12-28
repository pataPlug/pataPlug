const crypto = require("node:crypto");
const { Pool } = require("pg");

const API_BASE = "https://vonipay-api.onrender.com/api/v1";
const PRICE_KES = 12;
let pool;
let schemaReady;
const checkoutAttempts = new Map();

function db() {
  if (!process.env.DATABASE_URL) throw new Error("Billing database is not configured (DATABASE_URL).");
  if (!pool) pool = new Pool({
    connectionString: process.env.DATABASE_URL,
    ssl: process.env.DATABASE_URL.includes("localhost") ? false : { rejectUnauthorized: false },
    max: 5,
    idleTimeoutMillis: 30000,
    connectionTimeoutMillis: 10000
  });
  return pool;
}

async function ready() {
  if (!schemaReady) schemaReady = (async () => {
    await db().query(`
      CREATE TABLE IF NOT EXISTS pataplug_payments (
        id UUID PRIMARY KEY,
        phone TEXT NOT NULL,
        amount INTEGER NOT NULL CHECK (amount = 12),
        provider_reference TEXT UNIQUE,
        status TEXT NOT NULL DEFAULT 'creating',
        provider_status TEXT,
        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
      CREATE INDEX IF NOT EXISTS pataplug_payments_phone_idx ON pataplug_payments(phone, created_at DESC);
      CREATE TABLE IF NOT EXISTS pataplug_subscriptions (
        phone TEXT PRIMARY KEY,
        expires_at TIMESTAMPTZ NOT NULL,
        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
      );
    `);
  })().catch(err => { schemaReady = null; throw err; });
  return schemaReady;
}

function send(res, status, body) {
  res.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff"
  });
  res.end(JSON.stringify(body));
}

async function bodyJson(req) {
  let raw = "";
  for await (const chunk of req) {
    raw += chunk;
    if (raw.length > 8192) throw new Error("Request body too large.");
  }
  try { return JSON.parse(raw || "{}"); }
  catch { throw new Error("Invalid JSON request."); }
}

function normalizePhone(value) {
  let phone = String(value || "").replace(/[\s()-]/g, "");
  if (phone.startsWith("+")) phone = phone.slice(1);
  if (/^0[17]\d{8}$/.test(phone)) phone = "254" + phone.slice(1);
  if (!/^254[17]\d{8}$/.test(phone)) return null;
  return phone;
}

async function voni(path, options = {}) {
  const key = process.env.VONIPAY_API_KEY;
  const secret = process.env.VONIPAY_API_SECRET;
  if (!key || !secret) throw new Error("VoniPay credentials are not configured on the server.");
  const response = await fetch(API_BASE + path, {
    ...options,
    headers: {
      "X-API-Key": key,
      "X-API-Secret": secret,
      ...(options.headers || {}),
      ...(options.body ? { "content-type": "application/json" } : {})
    },
    signal: AbortSignal.timeout(25000)
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.detail || data.message || "VoniPay request failed (" + response.status + ").");
    error.status = response.status >= 400 && response.status < 500 ? 502 : 503;
    throw error;
  }
  return data;
}

function statusOf(data) {
  const value = data?.status ?? data?.state ?? data?.transaction?.status ?? data?.transaction?.state ?? "pending";
  return String(value).toLowerCase();
}

async function reconcile(reference) {
  const result = await voni("/merchant/transactions/" + encodeURIComponent(reference));
  const state = statusOf(result);
  const client = db();
  const found = await client.query("SELECT id, phone, status FROM pataplug_payments WHERE provider_reference = $1", [reference]);
  if (!found.rowCount) return null;
  const payment = found.rows[0];

  if (state === "success" && payment.status !== "success") {
    const cx = await client.connect();
    try {
      await cx.query("BEGIN");
      const changed = await cx.query(
        "UPDATE pataplug_payments SET status='success', provider_status=$2, updated_at=NOW() WHERE id=$1 AND status <> 'success' RETURNING phone",
        [payment.id, state]
      );
      if (changed.rowCount) {
        await cx.query(`
          INSERT INTO pataplug_subscriptions(phone, expires_at, updated_at)
          VALUES ($1, NOW() + INTERVAL '24 hours', NOW())
          ON CONFLICT (phone) DO UPDATE
          SET expires_at = GREATEST(pataplug_subscriptions.expires_at, NOW()) + INTERVAL '24 hours',
              updated_at = NOW()
        `, [changed.rows[0].phone]);
      }
      await cx.query("COMMIT");
    } catch (e) { await cx.query("ROLLBACK"); throw e; }
    finally { cx.release(); }
  } else if (["failed", "reversed", "cancelled"].includes(state)) {
    await client.query(
      "UPDATE pataplug_payments SET status=$2, provider_status=$2, updated_at=NOW() WHERE id=$1 AND status <> 'success'",
      [payment.id, state]
    );
  } else {
    await client.query(
      "UPDATE pataplug_payments SET provider_status=$2, status=CASE WHEN status='success' THEN status ELSE 'pending' END, updated_at=NOW() WHERE id=$1",
      [payment.id, state]
    );
  }

  const current = await client.query(
    "SELECT expires_at FROM pataplug_subscriptions WHERE phone=$1",
    [payment.phone]
  );
  const expiry = current.rows[0]?.expires_at || null;
  return {
    reference,
    status: state,
    access_active: !!expiry && new Date(expiry).getTime() > Date.now(),
    access_expires_at: expiry ? new Date(expiry).toISOString() : null
  };
}

async function handleBilling(req, res, url) {
  if (!url.pathname.startsWith("/api/billing/")) return false;
  if (req.method === "OPTIONS") {
    res.writeHead(204, { "access-control-allow-methods": "GET, POST, OPTIONS", "access-control-allow-headers": "content-type" });
    res.end(); return true;
  }
  if (req.method !== "GET" && req.method !== "POST") {
    send(res, 405, { detail: "Method not allowed." }); return true;
  }

  try {
    if (url.pathname === "/api/billing/health" && req.method === "GET") {
      if (!process.env.VONIPAY_API_KEY || !process.env.VONIPAY_API_SECRET || !process.env.DATABASE_URL) {
        send(res, 503, { status: "not_ready", detail: "Billing database or VoniPay credentials are not configured." });
        return true;
      }
      await ready();
      await db().query("SELECT 1");
      send(res, 200, { status: "ready", provider: "VoniPay", price_kes: PRICE_KES, duration_hours: 24 });
      return true;
    }
    await ready();
    if (url.pathname === "/api/billing/checkout" && req.method === "POST") {
      const ip = String(req.headers["x-forwarded-for"] || req.socket.remoteAddress || "unknown").split(",")[0].trim();
      const now = Date.now();
      const attempts = (checkoutAttempts.get(ip) || []).filter(t => now - t < 10 * 60 * 1000);
      if (attempts.length >= 3) { send(res, 429, { detail: "Too many payment prompts. Wait 10 minutes and try again." }); return true; }
      attempts.push(now); checkoutAttempts.set(ip, attempts);
      const body = await bodyJson(req);
      const phone = normalizePhone(body.phone);
      if (!phone) { send(res, 400, { detail: "Enter a valid Kenyan mobile number." }); return true; }
      if (Number(body.amount) !== PRICE_KES) { send(res, 400, { detail: "PataPlug daily access costs KSh 12." }); return true; }

      const id = crypto.randomUUID();
      await db().query(
        "INSERT INTO pataplug_payments(id, phone, amount, status) VALUES($1,$2,$3,'creating')",
        [id, phone, PRICE_KES]
      );
      try {
        const payment = await voni("/merchant/payments/phone", {
          method: "POST",
          headers: { "Idempotency-Key": "pataplug-" + id },
          body: JSON.stringify({ amount: PRICE_KES, phone, description: "PataPlug 24-hour access" })
        });
        if (!payment.reference) throw new Error("VoniPay did not return a transaction reference.");
        await db().query(
          "UPDATE pataplug_payments SET provider_reference=$2, status='pending', provider_status=$3, updated_at=NOW() WHERE id=$1",
          [id, payment.reference, statusOf(payment)]
        );
        send(res, 202, { reference: payment.reference, status: statusOf(payment), amount: PRICE_KES, phone });
      } catch (e) {
        await db().query("UPDATE pataplug_payments SET status='failed', updated_at=NOW() WHERE id=$1", [id]);
        throw e;
      }
      return true;
    }

    if (url.pathname === "/api/billing/subscription" && req.method === "GET") {
      const phone = normalizePhone(url.searchParams.get("phone"));
      if (!phone) { send(res, 400, { detail: "Enter a valid Kenyan mobile number." }); return true; }
      const result = await db().query(
        "SELECT expires_at FROM pataplug_subscriptions WHERE phone=$1",
        [phone]
      );
      const expiry = result.rows[0]?.expires_at || null;
      const active = !!expiry && new Date(expiry).getTime() > Date.now();
      send(res, 200, { phone, active, expires_at: expiry ? new Date(expiry).toISOString() : null });
      return true;
    }

    if (url.pathname === "/api/billing/history" && req.method === "GET") {
      const phone = normalizePhone(url.searchParams.get("phone"));
      if (!phone) { send(res, 400, { detail: "Enter a valid Kenyan mobile number." }); return true; }
      const result = await db().query(
        "SELECT provider_reference AS reference, amount, status, provider_status, created_at FROM pataplug_payments WHERE phone=$1 ORDER BY created_at DESC LIMIT 50",
        [phone]
      );
      send(res, 200, { payments: result.rows });
      return true;
    }

    const match = url.pathname.match(/^\/api\/billing\/status\/([A-Za-z0-9_-]{4,100})$/);
    if (match && req.method === "GET") {
      const result = await reconcile(match[1]);
      if (!result) { send(res, 404, { detail: "Payment reference not found." }); return true; }
      send(res, 200, result); return true;
    }

    send(res, 404, { detail: "Billing endpoint not found." }); return true;
  } catch (error) {
    console.error("PataPlug billing error:", error.message);
    const status = error.status || (error.message.includes("not configured") ? 503 : 500);
    send(res, status, { detail: error.message || "Billing service unavailable." });
    return true;
  }
}

module.exports = { handleBilling };
