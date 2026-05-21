CREATE TABLE IF NOT EXISTS vehicules (
  plaque TEXT PRIMARY KEY,
  profil TEXT NOT NULL,
  expiration_abonnement TEXT
);

CREATE TABLE IF NOT EXISTS sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  plaque TEXT NOT NULL,
  heure_entree TEXT,
  heure_sortie TEXT,
  place_attribuee TEXT,
  montant REAL,
  statut_paiement TEXT,
  FOREIGN KEY(plaque) REFERENCES vehicules(plaque)
);

CREATE TABLE IF NOT EXISTS places (
  id TEXT PRIMARY KEY,
  zone TEXT,
  statut TEXT,
  derniere_maj TEXT
);

CREATE TABLE IF NOT EXISTS tarifs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  regles_horaires TEXT,
  weekend TEXT,
  nuit TEXT,
  plafond_journalier REAL
);

CREATE INDEX IF NOT EXISTS idx_sessions_plaque ON sessions(plaque);
CREATE INDEX IF NOT EXISTS idx_sessions_heure_entree ON sessions(heure_entree);
