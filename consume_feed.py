import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.request import urlopen

DEFAULT_FEED_PATH = Path("feed_ready.json")
DEFAULT_REMOTE_URL = "https://ionut-systems.github.io/feed_ready.json"
DEFAULT_STATE_PATH = Path("seen_feed_ids.json")
DEFAULT_OUTBOX_PATH = Path("outbox_posts.txt")


class FeedConsumerError(ValueError):
    """Levée lorsque le flux JSON ne respecte pas le contrat attendu."""


def load_seen_ids(state_path: Path) -> set[str]:
    if not state_path.exists():
        return set()
    raw = json.loads(state_path.read_text(encoding="utf-8"))
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise FeedConsumerError(f"État invalide dans {state_path} : liste de chaînes attendue.")
    return set(raw)


def save_seen_ids_atomic(state_path: Path, ids: set[str]) -> None:
    tmp_path = state_path.with_suffix(state_path.suffix + ".tmp")
    payload = json.dumps(sorted(ids), ensure_ascii=False, indent=2) + "\n"
    tmp_path.write_text(payload, encoding="utf-8")
    tmp_path.replace(state_path)


def validate_feed_items(data: Any) -> list[dict[str, str]]:
    if not isinstance(data, list):
        raise FeedConsumerError("Format de flux invalide : une liste JSON était attendue.")

    validated: list[dict[str, str]] = []
    required_keys = ("id", "nom_outil", "categorie", "post_text", "url")

    for idx, entry in enumerate(data, start=1):
        if not isinstance(entry, dict):
            raise FeedConsumerError(f"Élément #{idx} invalide : objet JSON attendu.")
        for key in required_keys:
            val = entry.get(key)
            if not isinstance(val, str) or not val.strip():
                raise FeedConsumerError(
                    f"Élément #{idx} ({entry.get('id', '?')}) : champ '{key}' manquant ou vide."
                )
        validated.append({k: entry[k].strip() for k in required_keys})

    return validated


def read_feed(local_path: Path, remote_url: str, use_remote: bool) -> list[dict[str, str]]:
    if use_remote:
        with urlopen(remote_url, timeout=15) as resp:
            raw_data = json.loads(resp.read().decode("utf-8"))
        return validate_feed_items(raw_data)

    if not local_path.exists():
        raise FileNotFoundError(
            f"Fichier local {local_path} introuvable. Lance d'abord build_hub.py."
        )
    raw_data = json.loads(local_path.read_text(encoding="utf-8"))
    return validate_feed_items(raw_data)


def dispatch_item(item: dict[str, str], outbox_path: Path, dry_run: bool) -> None:
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    formatted_block = (
        f"============================================================\n"
        f"[{timestamp}] ID: {item['id']} | Catégorie: {item['categorie']} | Outil: {item['nom_outil']}\n"
        f"------------------------------------------------------------\n"
        f"{item['post_text']}\n"
        f"============================================================\n\n"
    )

    if dry_run:
        print(f"[DRY-RUN] À traiter -> {item['id']} ({item['nom_outil']})")
        return

    with outbox_path.open(mode="a", encoding="utf-8") as f:
        f.write(formatted_block)
    print(f"[OK] Exporté dans {outbox_path} -> {item['id']} ({item['nom_outil']})")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Consomme feed_ready.json de façon idempotente et sans dépendance externe."
    )
    parser.add_argument(
        "--feed-file",
        type=Path,
        default=DEFAULT_FEED_PATH,
        help="Chemin vers feed_ready.json local (défaut: feed_ready.json).",
    )
    parser.add_argument(
        "--remote",
        action="store_true",
        help="Lit le flux publié en ligne au lieu du fichier local.",
    )
    parser.add_argument(
        "--remote-url",
        type=str,
        default=DEFAULT_REMOTE_URL,
        help="URL du feed distant si --remote est activé.",
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=DEFAULT_STATE_PATH,
        help="Fichier de suivi des IDs déjà traités (défaut: seen_feed_ids.json).",
    )
    parser.add_argument(
        "--outbox-file",
        type=Path,
        default=DEFAULT_OUTBOX_PATH,
        help="Fichier local de sortie des contenus prêts (défaut: outbox_posts.txt).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simule le traitement sans écrire dans outbox_posts.txt ni mettre à jour l'état.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    seen_ids = load_seen_ids(args.state_file)
    items = read_feed(args.feed_file, args.remote_url, args.remote)

    pending = [item for item in items if item["id"] not in seen_ids]
    if not pending:
        print("[INFO] Aucun nouvel élément à traiter.")
        return

    for item in pending:
        dispatch_item(item, outbox_path=args.outbox_file, dry_run=args.dry_run)
        if not args.dry_run:
            seen_ids.add(item["id"])

    if not args.dry_run:
        save_seen_ids_atomic(args.state_file, seen_ids)
        print(f"[TERMINÉ] {len(pending)} élément(s) traité(s) et enregistré(s) dans {args.state_file}.")


if __name__ == "__main__":
    main()
