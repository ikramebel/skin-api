from fastapi import FastAPI, Query
from typing import Optional, Dict
import pandas as pd
import os
from cosmetic import enrich_database, RecommenderSystem, KNOWLEDGE_BASE

app = FastAPI()

# Chargement et enrichissement au démarrage
@app.on_event("startup")
async def startup_event():
    global recommender_system
    
    # Nom de votre fichier (doit être dans le même dossier que main.py)
    file_name = "base_cosmetique_enrichie.csv" 
    
    if not os.path.exists(file_name):
        raise FileNotFoundError(f"Le fichier {file_name} est introuvable dans le dossier du projet.")
    
    # Chargement des données
    df = pd.read_csv(file_name)
    
    # Enrichissement de la base
    enriched_df = enrich_database(df)
    
    # Initialisation du système de recommandation
    recommender_system = RecommenderSystem(enriched_df)

@app.get("/recommendations", response_model=Dict[str, str])
async def get_recommendations(
    skin_type: str = Query(..., description="Type de peau"),
    problem: Optional[str] = Query(None, description="Problème cutané")
):
    if skin_type not in KNOWLEDGE_BASE["skin_types"]:
        return {"error": f"Type de peau '{skin_type}' non reconnu."}
    
    recs = recommender_system.recommend(skin_type, problem)
    return recs

@app.get("/health")
async def health_check():
    return {"status": "ok"}
