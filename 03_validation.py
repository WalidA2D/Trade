# ============================================================
# TRADECLEANSE — NOTEBOOK 03 : Validation du Dataset Nettoye
# DCLE821 — QuantAxis Capital
# Etudiant(s) : ___________________________________
# Date        : ___________________________________
# ============================================================
#
# CONSIGNE GENERALE :
# Ce notebook valide que votre pipeline a correctement nettoye le dataset.
# Vous devez implementer au minimum 14 tests de validation (expectations).
#
# Deux approches possibles :
#   A) Utiliser la librairie Great Expectations (recommande en entreprise)
#      pip install great_expectations
#      Documentation : https://docs.greatexpectations.io
#
#   B) Implementer vos propres tests avec pandas + assertions Python
#      (acceptable si vous documentez clairement chaque test)
#
# Pour chaque test, affichez clairement : [PASS] ou [FAIL] + le detail.
# A la fin, affichez un score : X/14 tests passes.
# ============================================================

import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

# Chargement du dataset nettoye
# ATTENTION : ce fichier doit avoir ete genere par 02_cleaning_pipeline.py
df = pd.read_csv('data/tradecleanse_clean.csv', low_memory=False)
print(f"Dataset nettoye charge : {df.shape[0]} lignes x {df.shape[1]} colonnes\n")

# ============================================================
# EXPECTATION 1 — Unicite de trade_id
# ============================================================
# Verifie qu'il n'existe aucun doublon sur la cle metier.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 2 — Colonnes obligatoires non nulles
# ============================================================
# Les colonnes suivantes ne doivent contenir aucun NaN :
# trade_id, counterparty_id, isin, trade_date,
# asset_class, price, quantity, default_flag

# --- Votre code ici ---

# ============================================================
# EXPECTATION 3 — settlement_date >= trade_date
# ============================================================
# Un reglement ne peut pas etre anterieur au trade.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 4 — bid < ask sur toutes les lignes
# ============================================================
# La fourchette de prix doit toujours etre dans le bon sens.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 5 — price dans la fourchette [bid * 0.995, ask * 1.005]
# ============================================================
# Un prix d'execution ne peut pas etre en dehors de la fourchette.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 6 — mid_price coherent avec (bid + ask) / 2
# ============================================================
# Tolerance : ecart < 1% du mid theorique.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 7 — asset_class dans le referentiel normalise
# ============================================================
# Seules ces valeurs sont acceptees : equity, bond, derivative, fx

# --- Votre code ici ---

# ============================================================
# EXPECTATION 8 — Pas de contradiction rating investissement + defaut
# ============================================================
# credit_rating AAA, AA ou A avec default_flag = 1 est impossible.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 9 — notional_eur > 0
# ============================================================
# Le montant notionnel doit etre strictement positif.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 10 — country_risk dans [0, 100]
# ============================================================

# --- Votre code ici ---

# ============================================================
# EXPECTATION 11 — Format ISIN valide
# ============================================================
# Un ISIN est compose de 2 lettres majuscules + 10 caracteres alphanumeriques.
# Regex : ^[A-Z]{2}[A-Z0-9]{10}$

# --- Votre code ici ---

# ============================================================
# EXPECTATION 12 — volatility_30d dans [0.1, 200]
# ============================================================

# --- Votre code ici ---

# ============================================================
# EXPECTATION 13 — Completude globale > 90%
# ============================================================
# Le taux de completude global (toutes colonnes confondues) doit
# etre superieur a 90%.

# --- Votre code ici ---

# ============================================================
# EXPECTATION 14 — Absence de PII en clair
# ============================================================
# Les colonnes counterparty_name et trader_id ne doivent PAS
# exister dans le dataset final (remplacees par leurs versions hashees).

# --- Votre code ici ---

# ============================================================
# SCORE FINAL
# ============================================================
# Affichez : "Score : X/14 expectations passees"
# Exportez les resultats dans un fichier ge_validation_report.csv

# --- Votre code ici ---
