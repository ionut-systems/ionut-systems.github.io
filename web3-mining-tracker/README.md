# Web3 Mining Tracker

Utilitaire léger en Python pour consolider les récompenses brutes, les frais journaliers et le rendement net estimé d'un parc de minage à partir d'un fichier CSV.

## Entrées & Sorties
- **Entrée :** CSV séparé par `;` (`miner_id`, `th_power`, `w_per_th`, `daily_reward_btc`, `daily_fee_btc`)
- **Sortie :** fichier JSON consolidé (`output_summary.json`)

## Dépendances
- Python 3.10+
- Aucune dépendance externe (bibliothèque standard uniquement)

## Utilisation
```bash
python mining_tracker.py --input sample_data/sample_miners.csv --output output_summary.json

## Lien avec le hub
https://ionut-systems.github.ion/
