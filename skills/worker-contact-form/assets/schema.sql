-- Contact form storage for example.com. Apply once:
--   npx wrangler d1 execute my-site --remote --file schema.sql --config wrangler.site.jsonc
CREATE TABLE IF NOT EXISTS leads (
  id TEXT PRIMARY KEY,
  created TEXT NOT NULL,
  name TEXT, email TEXT, website TEXT, message TEXT, tz TEXT, page TEXT,
  country TEXT, ua TEXT,
  status TEXT NOT NULL            -- new, sent, notify_failed, confirm_failed, held (link), capped (daily email ceiling)
);
CREATE INDEX IF NOT EXISTS leads_created ON leads (created);
-- counters for the per-visitor hourly limit and the daily email ceiling
CREATE TABLE IF NOT EXISTS buckets (k TEXT PRIMARY KEY, w INTEGER NOT NULL, n INTEGER NOT NULL);
