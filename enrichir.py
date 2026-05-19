import csv
import re

# Mapping de mots-clés → skin_type
KEYWORDS = {
    "MATURE": ["mature", "vieillissement", "anti-âge", "rides profondes", "perte de fermeté", "rides installées", "âge", "ménopause", "peau mature","rides", "peaux matures","anti-âge", "anti âge", "fermeté", "relâchement cutané", "signes de l\\\"âge", "rajeunissant", "liftant", "terne", "fatiguée", "dévitalisée", "sans éclat", "teint terne", "éclat", "coup d\\\"éclat", "luminosité"],
    "SECHE": ["peau sèche", "peaux sèches", "sécheresse", "déshydraté", "très sèche", "sèche à très", "peaux desséchées", "xérose", "tiraillements", "confort", "nutrition intense", "desquamation", "faible production de sébum", "manque d\\\"hydratation", "hydratation intense", "repulpe", "soif cutanée", "désaltérante"],
    "GRAS": ["peau grasse", "peaux grasses", "excès de sébum", "sébum", "matifiant", "matifie", "pores dilatés", "brillance", "surproduction de sébum"],
    "SENSIBLE": ["peau sensible", "peaux sensibles", "haute tolérance", "hypoallergénique", "sans parfum", "irritation", "rougeurs","apaisant", "réactive", "picotements", "fourmillements", "démangeaisons", "fragilisée", "atopique", "eczéma", "atopie", "dermatite atopique", "tendance atopique", "intolérante", "allergique", "réactive", "hypersensible", "hyper-réactive", "allergies", "irritée", "irritations", "peau fragilisée", "agressée", "calmante", "réparatrice", "apaisante"],
    "MIXTE": ["peau mixte", "peaux mixtes", "normale à mixte", "mixte à grasse", "zone T grasse", "zones sèches"],
    "ACNEIQUE": ["acnéique", "imperfections", "points noirs", "comédons", "tendance acnéique"],
    "NORMAL": ["peau normale", "peaux normales", "tous types de peau", "équilibrée"],
}

def deduce_skin_type(description):
    """Déduit le skin_type à partir des mots-clés dans la description."""
    if not description:
        return "INCONNU"
    
    desc_lower = description.lower()
    found = []
    
    for skin_type, keywords in KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in desc_lower:
                if skin_type not in found:
                    found.append(skin_type)
                break
    
    return ", ".join(found) if found else "INCONNU"

# Lire et enrichir le CSV
input_file  = "produits_visage.csv"
output_file = "produits_visage_enrichi.csv"

with open(input_file, "r", encoding="utf-8") as fin, \
     open(output_file, "w", newline="", encoding="utf-8") as fout:
    
    reader = csv.DictReader(fin)
    writer = csv.DictWriter(fout, fieldnames=reader.fieldnames)
    writer.writeheader()
    
    enriched = 0
    kept = 0
    
    for row in reader:
        # Si le skin_type est vide, on le déduit
        if not row["skin_type"].strip():
            deduced = deduce_skin_type(row["description"])
            row["skin_type"] = deduced
            if deduced != "INCONNU":
                enriched += 1
        else:
            # Si le skin_type est déjà présent, on le garde tel quel
            kept += 1
        
        writer.writerow(row)

print(f"✅ Terminé !")
print(f"   - {kept} produits avec skin_type existant (inchangé)")
print(f"   - {enriched} produits enrichis par déduction")
print(f"   → Résultat : {output_file}")