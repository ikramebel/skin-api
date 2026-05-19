import csv
import re

# Mapping de mots-clés → skin_type
KEYWORDS = {
    "MATURE": ["mature", "vieillissement", "anti-âge", "rides profondes", "perte de fermeté", "rides installées", "âge", "ménopause", "peau mature","rides", "peaux matures","anti-âge", "anti âge", "fermeté", "relâchement cutané", "signes de l\\\"âge", "rajeunissant", "liftant", "terne", "fatiguée", "dévitalisée", "sans éclat", "teint terne", "éclat", "coup d\\\"éclat", "luminosité", "densité", "redensifiant", "volume", "ovale du visage"],
    "SECHE": ["peau sèche", "peaux sèches", "sécheresse", "déshydraté", "très sèche", "sèche à très", "peaux desséchées", "xérose", "tiraillements", "confort", "nutrition intense", "desquamation", "faible production de sébum", "manque d\\\"hydratation", "hydratation intense", "repulpe", "soif cutanée", "désaltérante", "confortable", "apaisante", "nourrissante", "lipidique", "relipidant"],
    "GRAS": ["peau grasse", "peaux grasses", "excès de sébum", "sébum", "matifiant", "matifie", "pores dilatés", "brillance", "surproduction de sébum", "zone T", "luisante", "régulateur de sébum"],
    "SENSIBLE": ["peau sensible", "peaux sensibles", "haute tolérance", "hypoallergénique", "sans parfum", "irritation", "rougeurs","apaisant", "réactive", "picotements", "fourmillements", "démangeaisons", "fragilisée", "atopique", "eczéma", "atopie", "dermatite atopique", "tendance atopique", "intolérante", "allergique", "réactive", "hypersensible", "hyper-réactive", "allergies", "irritée", "irritations", "peau fragilisée", "agressée", "calmante", "réparatrice", "apaisante", "réconfort"],
    "MIXTE": ["peau mixte", "peaux mixtes", "normale à mixte", "mixte à grasse", "zone T grasse", "zones sèches", "déséquilibrée"],
    "ACNEIQUE": ["acnéique", "imperfections", "boutons", "points noirs", "comédons", "tendance acnéique", "purifiant", "anti-imperfections", "cicatrices d\"acné", "microkystes"],
    "NORMAL": ["peau normale", "peaux normales", "tous types de peau", "équilibrée", "saine", "idéale"],
}

# Mapping de mots-clés → skin_problem
SKIN_PROBLEMS = {
    "acne": ["acné", "imperfections", "boutons", "anti-imperfections", "acneique", "purifiant", "pustules", "papules", "kystes", "microkystes"],
    "blackheads": ["points noirs", "comédons", "désincrustant", "pores obstrués"],
    "dark spots": ["taches", "hyperpigmentation", "anti-taches", "éclaircissant", "unifiant", "mélasma", "lentigo", "taches brunes", "pigmentaires"],
    "pores": ["pores", "pores dilatés", "grain de peau", "resserrer les pores", "affiner le grain", "dilatés"],
    "wrinkles": ["rides", "ridules", "anti-âge", "vieillissement", "fermeté", "relâchement", "liftant", "anti-rides", "patte d\"oie", "front", "sillons", "plis", "expresssion"],
    "rougeurs": ["rougeurs", "rosacée", "couperose", "anti-rougeurs", "érythrose", "flushs", "capillaires"],
    "cicatrices": ["cicatrices", "réparateur", "cicatrisation", "marques", "post-acné"],
    "manque d\"éclat": ["terne", "fatiguée", "sans éclat", "luminosité", "éclat", "coup d\"éclat", "grisâtre", "fatigue"],
    "sécheresse": ["sécheresse", "déshydratation", "tiraillements", "desquamation", "xérose", "squames"],
    "sensibilité": ["sensible", "réactive", "intolérante", "hypersensible", "picotements", "brûlures", "démangeaisons"],
    "atopie": ["atopique", "eczéma", "démangeaisons", "atopie", "dermatite atopique"],
}

# Mapping de mots-clés → usage_time
USAGE_TIMES = {
    "Jour": ["jour", "matin", "diurne", "quotidien", "daily"],
    "Nuit": ["nuit", "soir", "nocturne"],
    "Indifférent": ["24h", "jour et nuit", "matin et soir", "tout moment"]
}

# Mapping de mots-clés → application_zone
APPLICATION_ZONES = {
    "Visage": ["visage", "facial", "face"],
    "Corps": ["corps", "corporel", "body"],
    "Yeux": ["yeux", "contour des yeux", "regard", "oculaire"],
    "Lèvres": ["lèvres", "labial"],
    "Mains": ["mains"],
    "Pieds": ["pieds"],
    "Cheveux": ["cheveux", "capillaire", "cuir chevelu"],
    "Décolleté": ["décolleté"],
    "Cou": ["cou", "cervical"]
}

def deduce_from_keywords(description, dictionary, default_value="INCONNU"):
    if not description:
        return default_value
    
    desc_lower = description.lower()
    found = []
    
    for category, keywords in dictionary.items():
        for kw in keywords:
            if kw.lower() in desc_lower:
                if category not in found:
                    found.append(category)
                break
    
    return ", ".join(found) if found else default_value


def deduce_skin_type(description):
    return deduce_from_keywords(description, KEYWORDS, "INCONNU")

def deduce_skin_problems(description):
    return deduce_from_keywords(description, SKIN_PROBLEMS, "")

def deduce_usage_time(description):
    return deduce_from_keywords(description, USAGE_TIMES, "Indifférent")

def deduce_application_zone(description):
    return deduce_from_keywords(description, APPLICATION_ZONES, "")

def get_recommendation(skin_type_query, skin_problem_query, input_csv_file="medi_market_produits_enrichi_reco.csv"):
    """Recommande un produit adapté et fournit ses conseils d\"application."""
    recommendations = []
    try:
        with open(input_csv_file, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Vérifier le type de peau
                skin_types_in_product = [st.strip().upper() for st in row.get("skin_type", "").split(",") if st.strip()]
                type_match = False
                if skin_type_query.upper() == "INCONNU" and not skin_types_in_product:
                    type_match = True
                elif skin_type_query.upper() != "INCONNU" and skin_type_query.upper() in skin_types_in_product:
                    type_match = True
                
                # Vérifier le problème cutané
                problem_match = False
                if skin_problem_query:
                    problems_in_product = [sp.strip().lower() for sp in row.get("skin_problems", "").split(",") if sp.strip()]
                    if skin_problem_query.lower() in problems_in_product:
                        problem_match = True
                else:
                    problem_match = True
                
                if type_match and problem_match:
                    recommendations.append(row)
    except FileNotFoundError:
        return {"error": f"Erreur: Le fichier {input_csv_file} n\"a pas été trouvé.", "product": None}
    
    if recommendations:
        best_product = recommendations[0]
        return {
            "product": best_product,
            "zone_application": best_product.get("application_zone", "Non spécifiée"),
            "moment_utilisation": best_product.get("usage_time", "Non spécifié")
        }
    else:
        return {"product": None, "zone_application": "Non spécifiée", "moment_utilisation": "Non spécifié"}

# --- Partie pour enrichir le CSV ---
input_file  = "medi_market_produits.csv"
output_file = "medi_market_produits_enrichi_reco.csv"

with open(input_file, "r", encoding="utf-8") as fin, \
     open(output_file, "w", newline="", encoding="utf-8") as fout:
    
    reader = csv.DictReader(fin)
    fieldnames = reader.fieldnames
    for col in ['skin_problems', 'usage_time', 'application_zone']:
        if col not in fieldnames:
            fieldnames.append(col)

    writer = csv.DictWriter(fout, fieldnames=fieldnames)
    writer.writeheader()
    
    enriched_types = 0
    kept_types = 0
    enriched_problems = 0
    enriched_usage_time = 0
    enriched_application_zone = 0
    
    for row in reader:
        original_skin_type = row.get("skin_type", "").strip()
        if not original_skin_type:
            deduced_type = deduce_skin_type(row["description"])
            row["skin_type"] = deduced_type
            if deduced_type != "INCONNU":
                enriched_types += 1
        else:
            kept_types += 1
        
        deduced_problems = deduce_skin_problems(row["description"])
        row["skin_problems"] = deduced_problems
        if deduced_problems:
            enriched_problems += 1

        deduced_usage_time = deduce_usage_time(row["description"])
        row["usage_time"] = deduced_usage_time
        if deduced_usage_time != "Indifférent":
            enriched_usage_time += 1

        deduced_application_zone = deduce_application_zone(row["description"])
        row["application_zone"] = deduced_application_zone
        if deduced_application_zone:
            enriched_application_zone += 1
        
        writer.writerow(row)

print(f"✅ Enrichissement terminé !")
print(f"   - {kept_types} produits avec skin_type existant (inchangé)")
print(f"   - {enriched_types} produits enrichis par déduction du skin_type")
print(f"   - {enriched_problems} produits enrichis par déduction des problèmes cutanés")
print(f"   - {enriched_usage_time} produits enrichis par déduction du moment d\"utilisation")
print(f"   - {enriched_application_zone} produits enrichis par déduction de la zone d\"application")
print(f"   → Résultat : {output_file}")

# --- Exemples d\"utilisation de la fonction de recommandation ---
print("\n--- Exemples de Recommandation Personnalisée ---")

def display_recommendation(skin_type, skin_problem):
    print(f"\nRecommandation pour Peau {skin_type} et problème de {skin_problem if skin_problem else 'aucun problème spécifique'}:")
    result = get_recommendation(skin_type, skin_problem)
    if result["product"]:
        prod = result["product"]
        print(f"  Produit recommandé: {prod["name"]}")
        print(f"  Marque: {prod["brand"]}")
        print(f"  Type de peau détecté: {prod["skin_type"]}")
        print(f"  Problèmes cutanés détectés: {prod["skin_problems"] if prod["skin_problems"] else 'Aucun'}")
        print(f"  Zone d\"application: {result["zone_application"]}")
        print(f"  Moment d\"utilisation: {result["moment_utilisation"]}")
        print(f"  Lien: {prod["product_link"]}")
    else:
        print("  Aucun produit trouvé pour cette combinaison.")

# Exemples d\"appels
display_recommendation("GRAS", "acne")
display_recommendation("MATURE", "dark spots")
display_recommendation("SENSIBLE", None)
display_recommendation("SECHE", "sécheresse")
