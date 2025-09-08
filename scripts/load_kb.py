import os, requests
API = os.getenv("API_URL", "http://localhost:8000")
TOKEN = os.getenv("TOKEN")
if not TOKEN:
    raise SystemExit("TOKEN manquant. Fais: export TOKEN=ey...")
def ingest(title, snippet):
    r = requests.post(
        f"{API}/kb/ingest",
        json={"title": title, "snippet": snippet},
        headers={"Authorization": f"Bearer {TOKEN}"},
        timeout=30
    )
    print(f"Ingest: {title} {r.status_code}")
if __name__ == "__main__":
    ingest("Réinitialiser un mot de passe", "Paramètres > Sécurité > Réinitialiser. Un email est envoyé.")
    ingest("Mettre à jour un moyen de paiement", "Facturation > Moyens de paiement > Ajouter une carte.")
    ingest("Délai de réponse support", "Réponse du support sous 4h ouvrées (P2).")
