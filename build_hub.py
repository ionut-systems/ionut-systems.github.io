import csv
import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

CSV_FILE = Path("offers.csv")
HTML_OUTPUT = Path("index.html")
JSON_FEED_OUTPUT = Path("feed_ready.json")
SITEMAP_OUTPUT = Path("sitemap.xml")
ROBOTS_OUTPUT = Path("robots.txt")

SITE_URL = "https://ionut-systems.github.io/"
SITE_TITLE = "Ionut Systems — Outils, Automatisations & Suivi"
SITE_DESCRIPTION = (
    "Sélection pragmatique de logiciels, pipelines data et outils suivis en "
    "conditions réelles. Chaque fiche précise l'usage concret et ses limites."
)

REQUIRED_COLUMNS = [
    "id",
    "categorie",
    "nom_outil",
    "probleme_cible",
    "cas_usage",
    "limites",
    "lien_affilie",
    "cta_label",
    "statut",
]
ACTIVE_STATUSES = {"pret", "publie"}


class HubValidationError(ValueError):
    """Levée lorsque offers.csv contient des données invalides ou incomplètes."""


def slugify_category(category: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", category.lower()).strip("-")
    return slug or "autre"


def is_safe_url(url: str) -> bool:
    if not url or any(ch.isspace() for ch in url):
        return False
    parsed = urlparse(url)
    if parsed.scheme in {"https", "http"}:
        return bool(parsed.netloc)
    if parsed.scheme == "mailto":
        return bool(parsed.path and "@" in parsed.path)
    return False


def validate_row(row: dict, line_num: int, seen_ids: set[str]) -> dict:
    cleaned = {
        k: (v or "").strip()
        for k, v in row.items()
        if k is not None and k.strip() != ""
    }

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in cleaned]
    if missing_cols:
        raise HubValidationError(
            f"Colonnes manquantes dans offers.csv : {', '.join(missing_cols)}"
        )

    offer_id = cleaned["id"]
    if not offer_id:
        raise HubValidationError(f"Ligne {line_num} : 'id' est obligatoire.")
    if offer_id in seen_ids:
        raise HubValidationError(f"Ligne {line_num} : doublon détecté sur 'id' ({offer_id}).")
    seen_ids.add(offer_id)

    for field in ("categorie", "nom_outil", "probleme_cible", "cas_usage", "limites", "lien_affilie"):
        if not cleaned[field]:
            raise HubValidationError(
                f"Ligne {line_num} ({offer_id}) : le champ '{field}' est vide."
            )

    if not is_safe_url(cleaned["lien_affilie"]):
        raise HubValidationError(
            f"Ligne {line_num} ({offer_id}) : URL invalide ou non sécurisée -> {cleaned['lien_affilie']}"
        )

    cleaned["statut"] = cleaned["statut"].lower()
    if cleaned["statut"] not in {"brouillon", "pret", "publie"}:
        raise HubValidationError(
            f"Ligne {line_num} ({offer_id}) : statut inconnu '{cleaned['statut']}'."
        )

    return cleaned


def load_offers(csv_path: Path) -> list[dict]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {csv_path}")

    offers: list[dict] = []
    seen_ids: set[str] = set()

    with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        if not reader.fieldnames:
            raise HubValidationError("Le fichier offers.csv est vide.")

        clean_headers = [h.strip() for h in reader.fieldnames if h and h.strip()]
        missing_headers = [col for col in REQUIRED_COLUMNS if col not in clean_headers]
        if missing_headers:
            raise HubValidationError(
                f"En-têtes manquants dans offers.csv : {', '.join(missing_headers)}"
            )

        for idx, row in enumerate(reader, start=2):
            if not any((v or "").strip() for v in row.values() if v is not None):
                continue
            validated = validate_row(row, line_num=idx, seen_ids=seen_ids)
            if validated["statut"] in ACTIVE_STATUSES:
                offers.append(validated)

    return offers


def render_card(offer: dict) -> str:
    cat = html.escape(offer["categorie"])
    cat_slug = html.escape(slugify_category(offer["categorie"]), quote=True)
    nom = html.escape(offer["nom_outil"])
    probleme = html.escape(offer["probleme_cible"])
    usage = html.escape(offer["cas_usage"])
    limites = html.escape(offer["limites"])
    lien = html.escape(offer["lien_affilie"], quote=True)
    cta = html.escape(offer["cta_label"] or "Accéder à l'outil")

    return f"""
        <article class="card" data-category="{cat_slug}">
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
            <a class="cta" href="{lien}" target="_blank" rel="noopener noreferrer nofollow sponsored">{cta} &rarr;</a>
        </article>
    """


def render_filters(offers: list[dict]) -> str:
    categories = list(dict.fromkeys(o["categorie"] for o in offers))
    if len(categories) <= 1:
        return ""

    buttons = [
        '<button type="button" class="filter-btn is-active" data-filter="all">Toutes</button>'
    ]
    for cat in categories:
        slug = html.escape(slugify_category(cat), quote=True)
        label = html.escape(cat)
        buttons.append(
            f'<button type="button" class="filter-btn" data-filter="{slug}">{label}</button>'
        )

    joined = "\n                ".join(buttons)
    return f"""        <nav class="filters" aria-label="Filtrer par catégorie">
                {joined}
        </nav>"""


def build_json_ld(offers: list[dict]) -> str:
    items = [
        {
            "@type": "ListItem",
            "position": i + 1,
            "name": o["nom_outil"],
            "description": o["cas_usage"],
            "url": o["lien_affilie"] if o["lien_affilie"].startswith("http") else SITE_URL,
        }
        for i, o in enumerate(offers)
    ]
    payload = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": SITE_TITLE,
        "description": SITE_DESCRIPTION,
        "url": SITE_URL,
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(items),
            "itemListElement": items,
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_html(offers: list[dict]) -> str:
    filters_html = render_filters(offers)
    cards_html = "\n".join(render_card(o) for o in offers)
    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    title_esc = html.escape(SITE_TITLE)
    desc_esc = html.escape(SITE_DESCRIPTION, quote=True)
    url_esc = html.escape(SITE_URL, quote=True)
    json_ld = build_json_ld(offers)

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title_esc}</title>
    <meta name="description" content="{desc_esc}">
    <meta name="robots" content="index, follow">
    <link rel="canonical" href="{url_esc}">
    <meta property="og:type" content="website">
    <meta property="og:title" content="{title_esc}">
    <meta property="og:description" content="{desc_esc}">
    <meta property="og:url" content="{url_esc}">
    <script type="application/ld+json">
{json_ld}
    </script>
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
        .filters {{
            display: flex;
            gap: 0.5rem;
            flex-wrap: wrap;
            margin-bottom: 1.25rem;
        }}
        .filter-btn {{
            background: var(--surface);
            color: var(--muted);
            border: 1px solid var(--border);
            padding: 0.35rem 0.8rem;
            border-radius: 999px;
            font-size: 0.85rem;
            cursor: pointer;
            transition: border-color 0.15s ease, color 0.15s ease, background 0.15s ease;
        }}
        .filter-btn:hover {{
            color: var(--text);
            border-color: var(--accent);
        }}
        .filter-btn.is-active {{
            background: rgba(88, 166, 255, 0.15);
            color: var(--accent);
            border-color: var(--accent);
            font-weight: 600;
        }}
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
        .card.is-hidden {{ display: none; }}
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
            <p>{desc_esc}</p>
            <div class="nav-links">
                <a href="https://github.com/ionut-systems" target="_blank" rel="noopener noreferrer">GitHub @ionut-systems</a>
                <a href="https://x.com/beezeweb" target="_blank" rel="noopener noreferrer">X @beezeweb</a>
                <a href="mailto:contact.beezeweb@gmail.com">Contact</a>
            </div>
        </header>

{filters_html}

        <main class="grid">
{cards_html}
        </main>

        <footer>
            <span>Transparence : certains liens sont des liens de parrainage ou d'affiliation sans surcoût.</span>
            <span>Dernière compilation : {updated_at}</span>
        </footer>
    </div>
    <script>
        (function () {{
            const buttons = document.querySelectorAll(".filter-btn");
            const cards = document.querySelectorAll(".card");
            if (!buttons.length || !cards.length) return;

            buttons.forEach((btn) => {{
                btn.addEventListener("click", () => {{
                    const filter = btn.getAttribute("data-filter");
                    buttons.forEach((b) => b.classList.toggle("is-active", b === btn));
                    cards.forEach((card) => {{
                        const match = filter === "all" || card.getAttribute("data-category") === filter;
                        card.classList.toggle("is-hidden", !match);
                    }});
                }});
            }});
        }})();
    </script>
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


def build_sitemap() -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>{html.escape(SITE_URL)}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
</urlset>
"""


def build_robots() -> str:
    return f"""User-agent: *
Allow: /

Sitemap: {SITE_URL}sitemap.xml
"""


def main() -> None:
    offers = load_offers(CSV_FILE)
    HTML_OUTPUT.write_text(build_html(offers), encoding="utf-8")

    feed = build_make_feed(offers)
    JSON_FEED_OUTPUT.write_text(
        json.dumps(feed, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    SITEMAP_OUTPUT.write_text(build_sitemap(), encoding="utf-8")
    ROBOTS_OUTPUT.write_text(build_robots(), encoding="utf-8")

    print(f"[OK] {len(offers)} offre(s) compilée(s) dans {HTML_OUTPUT}")
    print(f"[OK] {len(feed)} item(s) prêt(s) exporté(s) dans {JSON_FEED_OUTPUT}")
    print(f"[OK] Fichiers SEO générés : {SITEMAP_OUTPUT}, {ROBOTS_OUTPUT}")


if __name__ == "__main__":
    main()
