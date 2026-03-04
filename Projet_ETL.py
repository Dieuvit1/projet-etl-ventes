import pandas as pd

import logging

# Configurer le logging
logging.basicConfig(
    filename="etl.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# Charger les données
df = pd.read_csv("jeux_de_données.csv")

# =========================
# ETAPE 1 :  EXPLORATION DES DONNEES
# =========================

# Aperçu des données
print(df.head())

# Informations générales
print(df.info())

# Statistiques
print(df.describe())

# Vérifier les valeurs manquantes
print("Nombre de valeurs manquantes par colonne :",df.isnull().sum())

#verifier les doublons
print("Nombre de doublons :", df.duplicated().sum())


# =========================
# ETAPE 2 : NETTOYAGE DES DONNEES
# =========================

# Remplacer les noms manquants
df["Nom_produit"] = df["Nom_produit"].fillna("Inconnu")

# Remplacer la quantité manquante par la moyenne
df["Quantite_vendue"] = df["Quantite_vendue"].fillna(df["Quantite_vendue"].mean())

# Remplacer le prix manquant par la médiane
df["Prix_unitaire"] = df["Prix_unitaire"].fillna(df["Prix_unitaire"].median())


print("Données après nettoyage :")
print(df.isnull().sum())

# =========================
# ETAPE 3 : OUTLIERS (IQR)
# =========================

def detect_outliers_iqr(df, col):
    Q1 = df[col].quantile(0.25)
    Q3 = df[col].quantile(0.75)
    IQR = Q3 - Q1
    borne_inf = Q1 - 1.5 * IQR
    borne_sup = Q3 + 1.5 * IQR

    outliers = df[(df[col] < borne_inf) | (df[col] > borne_sup)]
    return borne_inf, borne_sup, outliers

# 1) Détection sur Quantite_vendue
bi_q, bs_q, out_q = detect_outliers_iqr(df, "Quantite_vendue")
print(f"Quantite_vendue -> borne_inf={bi_q:.2f}, borne_sup={bs_q:.2f}, nb_outliers={len(out_q)}")

# 2) Détection sur Prix_unitaire
bi_p, bs_p, out_p = detect_outliers_iqr(df, "Prix_unitaire")
print(f"Prix_unitaire -> borne_inf={bi_p:.2f}, borne_sup={bs_p:.2f}, nb_outliers={len(out_p)}")

if len(out_q) > 0:
    print("\nOutliers Quantite_vendue :")
    print(out_q)

if len(out_p) > 0:
    print("\nOutliers Prix_unitaire :")
    print(out_p)

df["Quantite_vendue"] = df["Quantite_vendue"].clip(lower=bi_q, upper=bs_q)
df["Prix_unitaire"] = df["Prix_unitaire"].clip(lower=bi_p, upper=bs_p)

print("\nDonnées après traitement des outliers :")
print(df.describe())


# =========================
# ETAPE 4 : Suppression des doublons
# =========================

cles_metier = ["ID_produit", "Date_vente"]

nb_doublons_metier = df.duplicated(subset=cles_metier).sum()
print("Doublons metier (ID_produit + Date_vente) :", nb_doublons_metier)

nb_doublons_metier_df = df[df.duplicated(subset=cles_metier, keep =False)].sort_values(by=cles_metier)
print(nb_doublons_metier_df)


# =========================
# ETAPE 5 : Validation croisée :
# =========================

def quality_check(df):
    print("\n=== VALIDATION QUALITE ===")
    print("Dimensions (lignes, colonnes) :", df.shape)
    print("\nValeurs manquantes :")
    print(df.isnull().sum())
    print("\nDoublons exacts :", df.duplicated().sum())
    print("Doublons métier (ID_produit + Date_vente) :", df.duplicated(subset=["ID_produit", "Date_vente"]).sum())
    print("\nStatistiques :")
    print(df[["Quantite_vendue", "Prix_unitaire"]].describe())

quality_check(df)


# =========================
# ETAPE 6 :  Gestion des erreurs et logging
# =========================

try:
    logging.info("Début du pipeline ETL")

 # Exemple : vérification de fichier
    # df = pd.read_csv("jeux_de_données.csv")
    
    logging.info("Chargement des données")

    #Vérification type date (on fera la conversion ensuite)
    # df["Date_vente"] = pd.to_datetime(df["Date_vente"], errors="coerce")

    logging.info("pipe ETL terminé avec succès")

except FileNotFoundError:
    logging.error("Fichier de données introuvable")
    print("Erreur : Fichier de données introuvable")

except Exception as e:
    logging.error(f"Erreur inattendue : {e}")
    print(f"Erreur inattendue : {e}")   


# =========================
# ETAPE 7 - TRANSFORMATION 1
# =========================

df["chiffre_affaires"] = df["Quantite_vendue"] * df["Prix_unitaire"]

print("\nAperçu après ajout CA:")
print(df.head())

#TRANFORMATION 2: conversion date

df["Date_vente"] = pd.to_datetime(df["Date_vente"], errors="coerce")
df = df.dropna(subset=["Date_vente"])

#verification si datyes ont échoués
nb_date_invalides = df["Date_vente"].isnull().sum()

print(f"\nNombre de dates invalides : {nb_date_invalides}")

ventes_par_jour = (
    df.groupby("Date_vente", as_index=False)
    .agg(
        CA_jour =("chiffre_affaires", "sum"),
        Quantite_jour = ("Quantite_vendue", "sum")
    )
    .sort_values("Date_vente")
)
print("\nVentes par jour :")
print(ventes_par_jour.head())



# =========================
# ETAPE 8 -  validation finale
# =========================


print("Dimensions du dataset :", df.shape)

print("\nValeurs manquantes :")
print(df.isnull().sum())

print("\nDoublons :", df.duplicated().sum())

print("\nStatistiques finales :")
print(df.describe())


df.to_csv("dataset_final_etl.csv", index=False)
ventes_par_jour.to_csv("ventes_par_jour.csv", index=False)