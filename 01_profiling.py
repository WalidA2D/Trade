# ============================================================
# TRADECLEANSE — NOTEBOOK 01 : Audit & Profiling Initial
# DCLE821 — QuantAxis Capital
# Etudiant(s) : ___________________________________
# Date        : ___________________________________
# ============================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings('ignore')

# ============================================================
# CELLULE 1 — Chargement multi-sources
# ============================================================
# CONSIGNE :
# Le dataset consolide 3 sources heterogenes :
#   - Bloomberg   : fichier CSV (colonnes marche : bid, ask, mid_price, price,
#                                volume_j, volatility_30d)
#   - Murex (SQL) : transactions internes (trade_id, dates, notional, quantity,
#                                          trader_id, asset_class)
#   - Refinitiv   : donnees fondamentales (credit_rating, sector,
#                                          counterparty_name, country_risk)
#
# TACHE :
#   1. Chargez tradecleanse_raw.csv avec les parametres d'import appropries.
#      Pensez a gerer : encodage, separateur, valeurs sentinelles connues,
#      types de colonnes.
#   2. Simulez les 3 sources en creant 3 sous-dataframes avec uniquement
#      les colonnes correspondant a chaque source.
#   3. Ajoutez une colonne "source" sur chacun avant consolidation.
#
# LIBRAIRIES SUGGÉREES : pandas, sqlite3 (pour simuler Murex en SQL)

# Valeurs sentinelles observees dans le fichier brut / export metier
text_sentinels = ['#N/A', 'N/A', '#VALUE!', '-', 'nd', 'null', 'NULL', 'NaN', 'nan']

# On force les identifiants et les colonnes mixtes en chaine pour eviter
# qu'un import automatique ne degrade des codes metier ou ne casse sur les sentinelles.
dtype_map = {
    'trade_id': 'string',
    'counterparty_id': 'string',
    'counterparty_name': 'string',
    'isin': 'string',
    'asset_class': 'string',
    'credit_rating': 'string',
    'sector': 'string',
    'trader_id': 'string',
    'volatility_30d': 'string',
    'country_risk': 'string',
}

df = pd.read_csv(
    'data/tradecleanse_raw.csv',
    sep=',',
    encoding='utf-8',
    low_memory=False,
    keep_default_na=True,
    na_values=text_sentinels,
    dtype=dtype_map,
    parse_dates=['trade_date', 'settlement_date'],
)

# Certaines sentinelles numeriques sont propres a l'export et doivent etre
# neutralisees des le chargement pour faciliter le profiling initial.
df['country_risk'] = df['country_risk'].replace(['99999', '-1'], np.nan)

bloomberg_cols = [
    'trade_id', 'isin', 'price', 'bid', 'ask',
    'mid_price', 'volume_j', 'volatility_30d'
]
murex_cols = [
    'trade_id', 'counterparty_id', 'trade_date', 'settlement_date',
    'asset_class', 'notional_eur', 'quantity', 'trader_id'
]
refinitiv_cols = [
    'counterparty_id', 'counterparty_name', 'credit_rating',
    'default_flag', 'sector', 'country_risk'
]

df_bloomberg = df[bloomberg_cols].copy()
df_bloomberg['source'] = 'Bloomberg'

import sqlite3

# Simulation de la source Murex via une table SQL intermediaire.
with sqlite3.connect(':memory:') as conn:
    df[murex_cols].to_sql('murex_trades', conn, index=False, if_exists='replace')
    df_murex = pd.read_sql_query(
        'SELECT * FROM murex_trades',
        conn,
        parse_dates=['trade_date', 'settlement_date']
    )
df_murex['source'] = 'Murex'

df_refinitiv = df[refinitiv_cols].copy()
df_refinitiv['source'] = 'Refinitiv'

source_frames = {
    'Bloomberg': df_bloomberg,
    'Murex': df_murex,
    'Refinitiv': df_refinitiv,
}

# Cette concat sert uniquement a illustrer la consolidation de sources
# heterogenes ; le profiling qui suit reste base sur le dataset brut "df".
df_sources_consolidees = pd.concat(source_frames.values(), ignore_index=True, sort=False)

print(f"Dataset brut charge : {df.shape[0]} lignes x {df.shape[1]} colonnes")
for source_name, source_df in source_frames.items():
    print(f"{source_name:10s} -> {source_df.shape[0]} lignes x {source_df.shape[1]} colonnes")


# ============================================================
# CELLULE 2 — Profiling initial
# ============================================================
# CONSIGNE :
# Produisez un rapport de profiling complet du dataset brut.
# Il doit contenir au minimum :
#   - Shape (nb lignes, nb colonnes)
#   - Types detectes par pandas
#   - Taux de valeurs manquantes par colonne (count + %)
#   - Statistiques descriptives (min, max, mean, std, quartiles)
#     pour toutes les colonnes numeriques
#   - Cardinalite (nb de valeurs uniques) pour les colonnes categorielles
#   - Distribution de chaque colonne categorielle (value_counts)
#   - Nombre de doublons exacts et doublons sur trade_id
#
# LIBRAIRIES SUGGÉREES : pandas (.describe, .isnull, .value_counts, .duplicated)

base_cols = df.columns.tolist()
numeric_cols = [
    'notional_eur', 'price', 'quantity', 'bid', 'ask',
    'mid_price', 'volume_j', 'volatility_30d',
    'default_flag', 'country_risk'
]
categorical_cols = df.select_dtypes(include=['object', 'string', 'category']).columns.tolist()

# Copie de travail pour le profiling : on convertit uniquement ce qui est
# necessaire aux controles sans alterer la representation brute chargee en cellule 1.
df_checks = df.copy()
for col in numeric_cols:
    df_checks[col] = pd.to_numeric(df_checks[col], errors='coerce')

df_checks['asset_class_normalized'] = df_checks['asset_class'].astype('string').str.strip().str.lower()
df_checks['credit_rating_normalized'] = df_checks['credit_rating'].astype('string').str.strip().str.upper()
df_checks['isin_normalized'] = df_checks['isin'].astype('string').str.strip()
df_checks['settlement_delay_days'] = (df_checks['settlement_date'] - df_checks['trade_date']).dt.days

exact_duplicates = int(df.duplicated().sum())
trade_id_duplicates = int(df.duplicated(subset=['trade_id']).sum())

profiling_overview = pd.DataFrame(
    {
        'metric': ['n_rows', 'n_columns', 'exact_duplicates', 'trade_id_duplicates'],
        'value': [df.shape[0], df.shape[1], exact_duplicates, trade_id_duplicates]
    }
)

types_report = df[base_cols].dtypes.astype(str).rename('dtype').to_frame()

missing_report = pd.DataFrame(
    {
        'missing_count': df[base_cols].isna().sum(),
        'missing_pct': (df[base_cols].isna().mean() * 100).round(2)
    }
).sort_values(['missing_count', 'missing_pct'], ascending=False)

numeric_summary = df_checks[numeric_cols].describe(percentiles=[0.25, 0.5, 0.75]).T
numeric_summary['missing_count'] = df_checks[numeric_cols].isna().sum()
numeric_summary = numeric_summary[
    ['count', 'missing_count', 'mean', 'std', 'min', '25%', '50%', '75%', 'max']
]

categorical_cardinality = pd.DataFrame(
    {
        'n_unique': df[categorical_cols].nunique(dropna=True),
        'missing_count': df[categorical_cols].isna().sum()
    }
).sort_values('n_unique', ascending=False)

categorical_distributions = {
    col: df[col].value_counts(dropna=False)
    for col in categorical_cols
}

duplicate_report = pd.DataFrame(
    {
        'duplicate_type': ['exact_duplicates', 'trade_id_duplicates'],
        'count': [exact_duplicates, trade_id_duplicates]
    }
)

print("\n=== Shape du dataset brut ===")
print(profiling_overview.to_string(index=False))

print("\n=== Types detectes par pandas ===")
print(types_report.to_string())

print("\n=== Valeurs manquantes par colonne ===")
print(missing_report.to_string())

print("\n=== Statistiques descriptives des colonnes numeriques ===")
print(numeric_summary.round(4).to_string())

print("\n=== Cardinalite des colonnes categorielles ===")
print(categorical_cardinality.to_string())

print("\n=== Doublons ===")
print(duplicate_report.to_string(index=False))

print("\n=== Distributions categorielles (top 10 si cardinalite elevee) ===")
for col in categorical_cols:
    print(f"\n[{col}]")
    distribution = categorical_distributions[col]
    if categorical_cardinality.loc[col, 'n_unique'] <= 20:
        print(distribution.to_string())
    else:
        print(distribution.head(10).to_string())
        print(f"... distribution complete disponible dans categorical_distributions['{col}']")


# ============================================================
# CELLULE 3 — Detection des anomalies
# ============================================================
# CONSIGNE :
# A partir du profiling, identifiez et quantifiez chaque anomalie.
# Pour chaque anomalie trouvee, vous devez indiquer :
#   - Le type (doublon / valeur manquante / outlier / incoherence / format...)
#   - La ou les colonnes concernees
#   - Le nombre de lignes impactees
#   - La criticite metier (impact sur le modele de risque)
#
# Construisez un dictionnaire ou DataFrame "anomalies_report" qui recense
# tout ce que vous avez trouve.
#
# RAPPEL DES COLONNES ET LEURS REGLES METIER :
#   trade_id          : doit etre unique
#   settlement_date   : doit etre >= trade_date (regle T+2 actions)
#   bid / ask         : bid doit toujours etre < ask
#   mid_price         : doit etre egal a (bid + ask) / 2
#   price             : doit se trouver dans la fourchette [bid, ask] +/- 0.5%
#   notional_eur      : doit etre positif (sauf position short documentee)
#   asset_class       : doit appartenir a {equity, bond, derivative, fx}
#   credit_rating     : valeurs valides AAA AA A BBB BB B CCC D
#   country_risk      : doit etre compris entre 0 et 100
#   volatility_30d    : doit etre > 0 et < 200
#   default_flag      : valeurs valides 0 ou 1 uniquement
#   credit_rating + default_flag : un emetteur note AAA/AA/A ne peut pas
#                                  avoir default_flag = 1 (contradiction)

anomalies = []

missing_impact_map = {
    'credit_rating': ('Elevee', 'perte d information cle pour le risque de contrepartie'),
    'volatility_30d': ('Elevee', 'variable cle incomplete pour le risque de marche'),
    'country_risk': ('Moyenne', 'signal pays incomplet pour le scoring')
}

for col, row in missing_report[missing_report['missing_count'] > 0].iterrows():
    criticite, impact = missing_impact_map.get(
        col,
        ('Moyenne', 'completude reduite pour les analyses aval')
    )
    anomalies.append(
        {
            'type_anomalie': 'valeur_manquante',
            'colonnes_concernees': col,
            'nb_lignes_impactees': int(row['missing_count']),
            'criticite_metier': criticite,
            'impact_modele_risque': impact,
            'details': f"{row['missing_pct']}% de valeurs manquantes"
        }
    )

valid_asset_classes = {'equity', 'bond', 'derivative', 'fx'}
valid_credit_ratings = {'AAA', 'AA', 'A', 'BBB', 'BB', 'B', 'CCC', 'D'}

settlement_before_trade_mask = (
    df_checks['settlement_date'].notna()
    & df_checks['trade_date'].notna()
    & (df_checks['settlement_date'] < df_checks['trade_date'])
)
bid_gt_ask_mask = (
    df_checks['bid'].notna()
    & df_checks['ask'].notna()
    & (df_checks['bid'] > df_checks['ask'])
)
theoretical_mid = (df_checks['bid'] + df_checks['ask']) / 2
mid_relative_gap = ((df_checks['mid_price'] - theoretical_mid).abs() / theoretical_mid.abs()).replace(
    [np.inf, -np.inf], np.nan
)
mid_incoherent_mask = (
    df_checks['mid_price'].notna()
    & theoretical_mid.notna()
    & (theoretical_mid != 0)
    & (mid_relative_gap > 0.01)
)
price_outside_range_mask = (
    df_checks['price'].notna()
    & df_checks['bid'].notna()
    & df_checks['ask'].notna()
    & (
        (df_checks['price'] < df_checks['bid'] * 0.995)
        | (df_checks['price'] > df_checks['ask'] * 1.005)
    )
)
notional_non_positive_mask = df_checks['notional_eur'].notna() & (df_checks['notional_eur'] <= 0)
asset_invalid_mask = (
    df_checks['asset_class'].notna()
    & ~df_checks['asset_class_normalized'].isin(valid_asset_classes)
)
rating_invalid_mask = (
    df_checks['credit_rating'].notna()
    & ~df_checks['credit_rating_normalized'].isin(valid_credit_ratings)
)
country_risk_out_of_range_mask = (
    df_checks['country_risk'].notna()
    & (
        (df_checks['country_risk'] < 0)
        | (df_checks['country_risk'] > 100)
    )
)
volatility_out_of_range_mask = (
    df_checks['volatility_30d'].notna()
    & (
        (df_checks['volatility_30d'] <= 0)
        | (df_checks['volatility_30d'] >= 200)
    )
)
default_flag_invalid_mask = (
    df_checks['default_flag'].notna()
    & ~df_checks['default_flag'].isin([0, 1])
)
rating_default_contradiction_mask = (
    df_checks['credit_rating_normalized'].isin(['AAA', 'AA', 'A'])
    & (df_checks['default_flag'] == 1)
)
isin_invalid_mask = (
    df_checks['isin'].notna()
    & ~df_checks['isin_normalized'].str.fullmatch(r'[A-Z]{2}[A-Z0-9]{10}')
)

rule_based_anomalies = [
    ('doublon', 'trade_id', trade_id_duplicates, 'Critique', 'risque de double comptage sur la cle metier', 'Doublons detectes sur trade_id'),
    ('doublon_exact', 'toutes les colonnes', exact_duplicates, 'Elevee', 'surcomptage possible dans les agregations', 'Lignes strictement identiques'),
    ('incoherence_date', 'settlement_date, trade_date', int(settlement_before_trade_mask.sum()), 'Critique', 'chronologie de reglement impossible', 'settlement_date < trade_date'),
    ('inversion_spread', 'bid, ask', int(bid_gt_ask_mask.sum()), 'Critique', 'carnet de prix incoherent pour la valorisation', 'bid > ask'),
    ('mid_price_incoherent', 'mid_price, bid, ask', int(mid_incoherent_mask.sum()), 'Elevee', 'prix de reference non fiable pour les controles de valorisation', 'Ecart > 1% avec le mid theorique'),
    ('price_hors_fourchette', 'price, bid, ask', int(price_outside_range_mask.sum()), 'Critique', 'prix d execution suspect pour le suivi des transactions', 'En dehors de [bid*0.995, ask*1.005]'),
    ('notional_non_positif', 'notional_eur', int(notional_non_positive_mask.sum()), 'Elevee', 'exposition economique incoherente', 'notional_eur <= 0'),
    ('referentiel_invalide', 'asset_class', int(asset_invalid_mask.sum()), 'Elevee', 'segmentation produit faussee pour les analyses', 'Valeur hors {equity, bond, derivative, fx}'),
    ('rating_invalide', 'credit_rating', int(rating_invalid_mask.sum()), 'Elevee', 'qualite de credit inexploitable telle quelle', 'Valeur hors referentiel autorise'),
    ('country_risk_hors_plage', 'country_risk', int(country_risk_out_of_range_mask.sum()), 'Elevee', 'score pays inutilisable pour le modele', 'Valeur hors [0, 100]'),
    ('volatility_hors_plage', 'volatility_30d', int(volatility_out_of_range_mask.sum()), 'Elevee', 'mesure de risque de marche incoherente', 'Valeur hors ]0, 200['),
    ('default_flag_invalide', 'default_flag', int(default_flag_invalid_mask.sum()), 'Critique', 'cible de modele potentiellement corrompue', 'Valeur differente de 0 ou 1'),
    ('contradiction_rating_defaut', 'credit_rating, default_flag', int(rating_default_contradiction_mask.sum()), 'Critique', 'contradiction majeure dans le signal de credit', 'AAA/AA/A avec default_flag = 1'),
    ('format_invalide', 'isin', int(isin_invalid_mask.sum()), 'Elevee', 'impossibilite de rattacher proprement les instruments', 'ISIN non conforme au format attendu')
]

for anomaly_type, columns, impacted_rows, criticite, impact, details in rule_based_anomalies:
    if impacted_rows > 0:
        anomalies.append(
            {
                'type_anomalie': anomaly_type,
                'colonnes_concernees': columns,
                'nb_lignes_impactees': impacted_rows,
                'criticite_metier': criticite,
                'impact_modele_risque': impact,
                'details': details
            }
        )

iqr_outlier_bounds = {}
for col in ['notional_eur', 'price', 'volume_j', 'volatility_30d']:
    series = df_checks[col].dropna()
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    iqr_outlier_bounds[col] = {'lower': lower, 'upper': upper}
    outlier_mask = df_checks[col].notna() & ((df_checks[col] < lower) | (df_checks[col] > upper))

    if int(outlier_mask.sum()) > 0:
        anomalies.append(
            {
                'type_anomalie': 'outlier_iqr',
                'colonnes_concernees': col,
                'nb_lignes_impactees': int(outlier_mask.sum()),
                'criticite_metier': 'Moyenne',
                'impact_modele_risque': 'valeurs extremes a investiguer, pas necessairement erronees',
                'details': f"Bornes IQR [{lower:.4f}, {upper:.4f}]"
            }
        )

anomalies_report = pd.DataFrame(anomalies)

if not anomalies_report.empty:
    criticity_order = {'Critique': 3, 'Elevee': 2, 'Moyenne': 1}
    anomalies_report['criticite_rank'] = anomalies_report['criticite_metier'].map(criticity_order).fillna(0)
    anomalies_report = anomalies_report.sort_values(
        ['criticite_rank', 'nb_lignes_impactees'],
        ascending=[False, False]
    ).drop(columns='criticite_rank').reset_index(drop=True)

print("\n=== Rapport d anomalies ===")
print(anomalies_report.to_string(index=False))


# ============================================================
# CELLULE 4 — Visualisations
# ============================================================
# CONSIGNE :
# Produisez au minimum 4 graphiques illustrant les anomalies detectees :
#   - Taux de valeurs manquantes par colonne (barh)
#   - Distribution de asset_class (toutes variantes)
#   - Scatter bid vs ask (mettre en evidence les inversions)
#   - Distribution du delai settlement - trade_date (histogramme)
#
# Sauvegardez le tout dans un seul fichier : 01_profiling_report.png

fig, axes = plt.subplots(2, 2, figsize=(18, 12))

# 1. Taux de valeurs manquantes par colonne
missing_plot = missing_report.sort_values('missing_pct', ascending=True)
axes[0, 0].barh(
    missing_plot.index.astype(str),
    missing_plot['missing_pct'],
    color=np.where(missing_plot['missing_pct'] > 0, 'tomato', 'steelblue')
)
axes[0, 0].set_title("Taux de valeurs manquantes par colonne")
axes[0, 0].set_xlabel("Pourcentage de NaN")
axes[0, 0].set_ylabel("Colonnes")

# 2. Distribution de asset_class avec toutes les variantes observees
asset_class_distribution = df['asset_class'].astype('string').str.strip().fillna('Missing').value_counts(dropna=False)
axes[0, 1].bar(asset_class_distribution.index.astype(str), asset_class_distribution.values, color='slateblue')
axes[0, 1].set_title("Distribution brute de asset_class")
axes[0, 1].set_xlabel("Variantes observees")
axes[0, 1].set_ylabel("Nombre de lignes")
axes[0, 1].tick_params(axis='x', rotation=75)

# 3. Scatter bid vs ask avec mise en evidence des inversions
inversion_mask = bid_gt_ask_mask
axes[1, 0].scatter(
    df_checks.loc[~inversion_mask, 'bid'],
    df_checks.loc[~inversion_mask, 'ask'],
    s=12,
    alpha=0.25,
    color='darkcyan',
    label='bid < ask'
)
axes[1, 0].scatter(
    df_checks.loc[inversion_mask, 'bid'],
    df_checks.loc[inversion_mask, 'ask'],
    s=24,
    alpha=0.9,
    color='crimson',
    label='bid > ask'
)
min_axis = np.nanmin([df_checks['bid'].min(), df_checks['ask'].min()])
max_axis = np.nanmax([df_checks['bid'].max(), df_checks['ask'].max()])
axes[1, 0].plot([min_axis, max_axis], [min_axis, max_axis], linestyle='--', color='black', linewidth=1)
axes[1, 0].set_title("Scatter bid vs ask")
axes[1, 0].set_xlabel("bid")
axes[1, 0].set_ylabel("ask")
axes[1, 0].legend()

# 4. Distribution du delai settlement - trade_date
delay_series = df_checks['settlement_delay_days'].dropna()
delay_min = int(delay_series.min())
delay_max = int(delay_series.max())
delay_bins = np.arange(delay_min - 0.5, delay_max + 1.5, 1)
axes[1, 1].hist(delay_series, bins=delay_bins, color='seagreen', edgecolor='white')
axes[1, 1].axvline(0, color='crimson', linestyle='--', linewidth=1, label='Seuil 0 jour')
axes[1, 1].axvline(2, color='orange', linestyle=':', linewidth=2, label='Repere T+2')
axes[1, 1].set_title("Distribution du delai de reglement")
axes[1, 1].set_xlabel("settlement_date - trade_date (jours)")
axes[1, 1].set_ylabel("Frequence")
axes[1, 1].legend()

plt.tight_layout()
plt.savefig('01_profiling_report.png', dpi=300, bbox_inches='tight')
plt.close(fig)

print("\nGraphique sauvegarde dans 01_profiling_report.png")
