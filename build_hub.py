import csv
import html
import json
from datetime import datetime
from pathlib import Path

CSV_FILE = Path("offers.csv")
HTML_OUTPUT = Path("index.html")
JSON_FEED_OUTPUT = Path("feed_ready.json")

ACTIVE_STATUSES = {"pret", "publie"}


def load_offers(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {csv_path}")

    offers = []
    with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        for row in reader:
            statut = (row.get("statut") or "").strip().lower()
            if statut in ACTIVE_STATUSES:
                offers.append({k: (v or "").strip() for k, v in row.items()})
    return offers


def render_card(offer: dict) -> str:
    cat = html.escape(offer["categorie"])
    nom = html.escape(offer["nom_outil"])
    probleme = html.escape(offer["probleme_cible"])
    usage = html.escape(offer["cas_usage"])
    limites = html.escape(offer["limites"])
    lien = html.escape(offer["lien_affilie"])
    cta = html.escape(offer["cta_label"] or "Accéder à l'outil")

    return f"""
        <article class="card">
            <div class="badge">{cat}</div>
            <h2>{nom}</h2>
            <div class="block">
                <span class="label">Problème résolu</span>
                <p>{probleme}</p>
            </div>
            <div class="block">
                <span class="label">Cas d'usage concret</span>
                <p>{usage}</p>
            </div>
            <div class="block warning">
                <span class="label">Limites &amp; vigilance</span>
                <p>{limites}</p>
            </div>
            <a class="cta" href="{lien}" target="_blank" rel="noopener noreferrer">{cta} &rarr;</a>
        </article>
    """


def build_html(offers: list[dict]) -> str:
    cards_html = "\n".join(render_card(o) for o in offers)
    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ionut Systems — Outils, Automatisations &amp; Suivi</title>
    <style>
        :root {{
            --bg: #0d1117;
            --surface: #161b22;
            --border: #30363d;
            --text: #e6edf3;
            --muted: #8b949e;
            --accent: #58a6ff;
            --warn-bg: rgba(210, 153, 34, 0.08);
            --warn-border: #d29922;
        }}
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.55;
            padding: 2rem 1rem;
        }}
        .container {{ max-width: 960px; margin: 0 auto; }}
        header {{
            border-bottom: 1px solid var(--border);
            padding-bottom: 1.5rem;
            margin-bottom: 2rem;
        }}
        header h1 {{ font-size: 1.75rem; margin-bottom: 0.4rem; }}
        header p {{ color: var(--muted); font-size: 0.98rem; }}
        .nav-links {{ margin-top: 0.9rem; display: flex; gap: 1rem; flex-wrap: wrap; }}
        .nav-links a {{
            color: var(--accent);
            text-decoration: none;
            font-size: 0.9rem;
            border: 1px solid var(--border);
            padding: 0.3rem 0.75rem;
            border-radius: 6px;
        }}
        .nav-links a:hover {{ border-color: var(--accent); }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.25rem;
        }}
        .card {{
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 1.35rem;
            display: flex;
            flex-direction: column;
            gap: 0.85rem;
        }}
        .badge {{
            align-self: flex-start;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: var(--accent);
            background: rgba(88, 166, 255, 0.12);
            padding: 0.2rem 0.55rem;
            border-radius: 4px;
        }}
        .card h2 {{ font-size: 1.2rem; }}
        .block .label {{
            display: block;
            font-size: 0.75rem;
            text-transform: uppercase;
            color: var(--muted);
            margin-bottom: 0.2rem;
            font-weight: 600;
        }}
        .block p {{ font-size: 0.92rem; color: var(--text); }}
        .warning {{
            background: var(--warn-bg);
            border-left: 3px solid var(--warn-border);
            padding: 0.55rem 0.75rem;
            border-radius: 0 6px 6px 0;
        }}
        .cta {{
            margin-top: auto;
            display: inline-block;
            text-align: center;
            background: var(--accent);
            color: #0d1117;
            font-weight: 600;
            text-decoration: none;
            padding: 0.6rem 1rem;
            border-radius: 6px;
            font-size: 0.92rem;
        }}
        .cta:hover {{ opacity: 0.9; }}
        footer {{
            margin-top: 3rem;
            padding-top: 1.25rem;
            border-top: 1px solid var(--border);
            color: var(--muted);
            font-size: 0.82rem;
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 0.5rem;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Ionut Systems — Boîte à outils &amp; Automatisations</h1>
            <p>Sélection pragmatique de logiciels, pipelines data et outils suivis en conditions réelles. Chaque fiche précise l'usage concret et ses limites.</p>
            <div class="nav-links">
                <a href="https://github.com/ionut-systems" target="_blank" rel="noopener noreferrer">GitHub @ionut-systems</a>
                <a href="https://x.com/beezeweb" target="_blank" rel="noopener noreferrer">X @beezeweb</a>
                <a href="mailto:contact.beezeweb@gmail.com">Contact</a>
            </div>
        </header>

        <main class="grid">
{cards_html}
        </main>

        <footer>
            <span>Transparence : certains liens sont des liens de parrainage ou d'affiliation sans surcoût.</span>
            <span>Dernière compilation : {updated_at}</span>
        </footer>
    </div>
</body>
</html>
"""


def build_make_feed(offers: list[dict]) -> list[dict]:
    """Prépare un flux JSON propre uniquement pour les items marqués 'pret'."""
    feed = []
    for o in offers:
        if o["statut"] == "pret":
            post_text = (
                f"{o['nom_outil']} ({o['categorie']})\n\n"
                f"Problème : {o['probleme_cible']}\n"
                f"Usage : {o['cas_usage']}\n"
                f"Limite à garder en tête : {o['limites']}\n\n"
                f"Détails & accès : {o['lien_affilie']}"
            )
            feed.append({
                "id": o["id"],
                "nom_outil": o["nom_outil"],
                "categorie": o["categorie"],
                "post_text": post_text,
                "url": o["lien_affilie"],
            })
    return feed


def main() -> None:
    offers = load_offers(CSV_FILE)
    HTML_OUTPUT.write_text(build_html(offers), encoding="utf-8")

    feed = build_make_feed(offers)
    JSON_FEED_OUTPUT.write_text(
        json.dumps(feed, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] {len(offers)} offre(s) compilée(s) dans {HTML_OUTPUT}")
    print(f"[OK] {len(feed)} item(s) prêt(s) exporté(s) dans {JSON_FEED_OUTPUT}")


if __name__ == "__main__":
    main()
