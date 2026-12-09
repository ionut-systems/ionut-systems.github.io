import argparse
import csv
import json
from pathlib import Path


def parse_float(value: str, field: str, row_num: int) -> float:
    try:
        num = float((value or "").replace(",", ".").strip())
    except ValueError as exc:
        raise ValueError(f"Ligne {row_num} : valeur numérique invalide pour '{field}' ({value!r}).") from exc
    if num < 0:
        raise ValueError(f"Ligne {row_num} : '{field}' ne peut pas être négatif.")
    return num


def compute_miner_metrics(row: dict[str, str], row_num: int) -> dict[str, object]:
    miner_id = (row.get("miner_id") or "").strip()
    if not miner_id:
        raise ValueError(f"Ligne {row_num} : 'miner_id' est obligatoire.")

    th_power = parse_float(row.get("th_power", "0"), "th_power", row_num)
    w_per_th = parse_float(row.get("w_per_th", "0"), "w_per_th", row_num)
    daily_reward_btc = parse_float(row.get("daily_reward_btc", "0"), "daily_reward_btc", row_num)
    daily_fee_btc = parse_float(row.get("daily_fee_btc", "0"), "daily_fee_btc", row_num)

    net_daily_btc = daily_reward_btc - daily_fee_btc
    net_monthly_btc = net_daily_btc * 30.0
    efficiency_ratio = (daily_fee_btc / daily_reward_btc * 100.0) if daily_reward_btc > 0 else 0.0

    return {
        "miner_id": miner_id,
        "th_power": th_power,
        "w_per_th": w_per_th,
        "daily_reward_btc": round(daily_reward_btc, 8),
        "daily_fee_btc": round(daily_fee_btc, 8),
        "net_daily_btc": round(net_daily_btc, 8),
        "net_monthly_btc": round(net_monthly_btc, 8),
        "fee_share_pct": round(efficiency_ratio, 2),
    }


def process_miners(csv_path: Path) -> list[dict[str, object]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {csv_path}")

    with csv_path.open(mode="r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=";")
        return [compute_miner_metrics(row, idx) for idx, row in enumerate(reader, start=2)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Calcule les métriques nettes de minage depuis un CSV.")
    parser.add_argument("--input", type=Path, default=Path("sample_data/sample_miners.csv"))
    parser.add_argument("--output", type=Path, default=Path("output_summary.json"))
    args = parser.parse_args()

    results = process_miners(args.input)
    args.output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[OK] {len(results)} mineur(s) analysé(s) -> {args.output}")


if __name__ == "__main__":
    main()
