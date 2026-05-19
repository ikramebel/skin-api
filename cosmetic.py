import pandas as pd
import re

# --- DICTIONNAIRE DE DÉDUCTION ---
# Ce dictionnaire contient les mots-clés pour identifier le type de peau, les problèmes et le type de produit.
KNOWLEDGE_BASE = {
    "skin_types": {
        "Grasse": ["grasse", "mixte à grasse", "excès de sébum", "brillance", "pores dilatés", "acnéique", "matifiant", "non comédogène"],
        "Sèche": ["sèche", "très sèche", "tiraillements", "déshydratée", "nourrissant", "baume", "riche", "atopie", "xérose"],
        "Mixte": ["mixte", "zone t"],
        "Sensible": ["sensible", "réactive", "rougeurs", "apaisant", "calmant", "hypoallergénique", "tolérance"],
        "Mature": ["mature", "vieillissement", "rides", "ridules", "fermeté", "relâchement", "anti-âge"]
    },
    "skin_problems": {
        "Acné": ["acné", "imperfections", "boutons", "comédons", "purifiant", "salicylique"],
        "Points Noirs": ["points noirs", "pores obstrués", "sébum", "nettoyant", "exfoliant"],
        "Pores": ["pores dilatés", "pores apparents", "grain de peau", "resserrer les pores", "matifiant"],
        "Hyperpigmentation": ["taches", "pigmentaire", "hyperpigmentation", "teint irrégulier", "brunâtre", "thiamidol", "vitamine c", "éclat", "anti-taches"],
        "Rides": ["rides", "ridules", "anti-âge", "vieillissement", "fermeté", "relâchement", "rétinol", "collagène", "peptides", "anti-rides"],
        "Déshydratation": ["déshydratée", "soif", "acide hyaluronique", "repulpant"],
        "Rougeurs": ["rougeurs", "couperose", "rosacée", "apaisant", "anti-rougeurs"],
        "Cernes/Poches": ["cernes", "poches", "contour des yeux", "regard"]
    },
    "application_area": {
        "Visage": ["visage", "facial", "face", "contour des yeux", "yeux", "lèvres"],
        "Corps": ["corps", "body", "mains", "pieds", "jambes", "bras"],
        "Cheveux": ["cheveux", "hair", "shampoing", "après-shampoing", "masque capillaire"],
        "Lèvres": ["lèvres", "labial", "baume à lèvres"]
    },
    "product_types": {
        "Gel": ["gel", "nettoyant", "lavant", "moussant", "mousse"],
        "Crème Hydratante": ["crème", "hydratant", "soin de jour", "soin de nuit", "émulsion", "baume"],
        "Écran Solaire": ["solaire", "spf", "uv", "protection solaire", "écran", "photoprotection"],
        "Sérum": ["sérum", "ampoule", "concentré", "booster"]
    }
}

def enrich_database(df):
    """Enrichit la base de données avec skin_type, skin_problem et product_type."""
    
    def detect_from_text(text, mapping):
        if pd.isna(text): return []
        text = text.lower()
        found = []
        for label, keywords in mapping.items():
            if any(kw in text for kw in keywords):
                found.append(label)
        return found

    # Fusionner les colonnes textuelles pour la recherche
    df['search_text'] = (df['nom'].fillna('') + " " + 
                         df['categorie'].fillna('') + " " + 
                         df['description'].fillna('') + " " + 
                         df['tags'].fillna('')).str.lower()

    # Déduction
    df['skin_types_detected'] = df['search_text'].apply(lambda x: detect_from_text(x, KNOWLEDGE_BASE['skin_types']))
    df["problems_detected"] = df["search_text"].apply(lambda x: detect_from_text(x, KNOWLEDGE_BASE["skin_problems"]))    
    df["application_area_detected"] = df["search_text"].apply(lambda x: detect_from_text(x, KNOWLEDGE_BASE["application_area"]))
    df['product_type'] = df['search_text'].apply(lambda x: detect_from_text(x, KNOWLEDGE_BASE['product_types']))
    
    # Nettoyage : on prend le premier type de produit détecté ou "Autre"
    df['main_product_type'] = df['product_type'].apply(lambda x: x[0] if x else "Autre")
    
    return df

class RecommenderSystem:
    def __init__(self, df):
        self.df = df

    def recommend(self, user_skin_type, user_problem=None):
        """Recommande un Gel, une Crème, un Écran Solaire et un Sérum (si besoin)."""
        
        # Filtrer par type de peau
        skin_mask = self.df["skin_types_detected"].apply(lambda x: user_skin_type in x or not x)
        filtered_df = self.df[skin_mask]
        
        # Filtrer pour les produits applicables au visage
        face_mask = filtered_df["application_area_detected"].apply(lambda x: "Visage" in x or not x) # Si aucune zone n'est détectée, on considère qu'il peut être pour le visage par défaut
        filtered_df = filtered_df[face_mask]
        
        # Si un problème est spécifié, on priorise les produits traitant ce problème
        if user_problem:
            problem_mask = filtered_df['problems_detected'].apply(lambda x: user_problem in x)
            problem_products = filtered_df[problem_mask]
        else:
            problem_products = pd.DataFrame()

        recommendations = {}
        types_to_find = ["Gel", "Crème Hydratante", "Écran Solaire", "Sérum"]
        
        for t in types_to_find:
            # Chercher d'abord dans les produits spécifiques au problème pour le Sérum et la Crème
            pool = problem_products if (not problem_products.empty and t in ["Sérum", "Crème Hydratante"]) else filtered_df
            
            match = pool[pool['main_product_type'] == t].head(1)
            
            # Fallback si pas de produit spécifique au problème trouvé
            if match.empty:
                match = filtered_df[filtered_df['main_product_type'] == t].head(1)
            
            if not match.empty:
                recommendations[t] = match.iloc[0]['nom']
            else:
                recommendations[t] = "Non disponible dans la base"
                
        return recommendations

# --- EXÉCUTION ---
if __name__ == "__main__":
    # Chargement
    input_path = 'produits_visage.csv'  # Assurez-vous que ce fichier existe et est enrichi
    df = pd.read_csv(input_path)
    
    # Enrichissement
    df_enriched = enrich_database(df)
    
    # Sauvegarde de la base enrichie
    output_path = 'base_cosmetique_enrichie.csv'
    df_enriched.drop(columns=['search_text']).to_csv(output_path, index=False)
    print(f"Base enrichie sauvegardée dans : {output_path}")
    
    # Initialisation du système de recommandation
    recommender = RecommenderSystem(df_enriched)
    
    # Test de recommandation
    test_skin = "Sensible"
    test_prob = "Rides"
    recs = recommender.recommend(test_skin, test_prob)
    
    print(f"\n--- Test de Recommandation ---")
    print(f"Profil : Peau {test_skin}, Problème : {test_prob}")
    for p_type, p_name in recs.items():
        print(f"- {p_type} : {p_name}")