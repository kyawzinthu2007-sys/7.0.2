-- Creator-defined promo codes that users can redeem once each for a
-- one-time TSO coin bonus. Managed from the "Tasks" screen in the creator
-- dashboard, alongside creator-defined tasks.
-- The backend also creates these objects automatically in init_db().

CREATE TABLE IF NOT EXISTS tso_promo_codes (
  code TEXT PRIMARY KEY,
  coins INTEGER NOT NULL,
  max_uses INTEGER,
  uses_count INTEGER NOT NULL DEFAULT 0,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_by TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS tso_promo_redemptions (
  code TEXT NOT NULL REFERENCES tso_promo_codes(code) ON DELETE CASCADE,
  username_key TEXT NOT NULL,
  redeemed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (code, username_key)
);
