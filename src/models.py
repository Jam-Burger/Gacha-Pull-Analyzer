from dataclasses import dataclass
import json
from pathlib import Path
from typing import List


@dataclass
class SoftPityRule:
    start: int
    end: int
    base_rate: float
    increment: float


@dataclass
class BannerConfig:
    game: str
    banner: str
    currency_name: str
    cost_per_pull: int
    hard_pity: int
    has_5050: bool
    has_guarantee: bool
    rate_up_chance: float
    max_copies: int
    soft_pity_rules: List[SoftPityRule]
    spark_pity: int | None = None

    @property
    def label(self) -> str:
        return f"{self.game} — {self.banner}"

    def get_rate_table(self) -> List[float]:
        """Returns 1-indexed probability of pulling a target rarity on pull p (index 0 unused)."""
        rates = [0.0] * (self.hard_pity + 1)
        for rule in self.soft_pity_rules:
            for p in range(rule.start, min(rule.end, self.hard_pity) + 1):
                rate = rule.base_rate + (p - rule.start) * rule.increment
                rates[p] = min(max(rate, 0.0), 1.0)
        rates[self.hard_pity] = 1.0
        return rates


def load_configs_from_dict(data: dict) -> List[BannerConfig]:
    game = data["game"]
    currency_name = data.get("currency_name", "Currency")
    cost_per_pull = data.get("cost_per_pull", 160)

    if "banners" in data:
        configs: List[BannerConfig] = []
        for banner_key, b in data["banners"].items():
            rules = [SoftPityRule(**r) for r in b["soft_pity_rules"]]
            configs.append(
                BannerConfig(
                    game=game,
                    banner=b.get("label", banner_key),
                    currency_name=currency_name,
                    cost_per_pull=cost_per_pull,
                    hard_pity=b["hard_pity"],
                    has_5050=b["has_5050"],
                    has_guarantee=b.get("has_guarantee", True),
                    rate_up_chance=b.get("rate_up_chance", 0.5 if b["has_5050"] else 1.0),
                    max_copies=b.get("max_copies", 7),
                    soft_pity_rules=rules,
                    spark_pity=b.get("spark_pity"),
                )
            )
        return configs

    rules = [SoftPityRule(**r) for r in data["soft_pity_rules"]]
    return [
        BannerConfig(
            game=game,
            banner=data["banner"],
            currency_name=currency_name,
            cost_per_pull=cost_per_pull,
            hard_pity=data["hard_pity"],
            has_5050=data["has_5050"],
            has_guarantee=data.get("has_guarantee", True),
            rate_up_chance=data.get("rate_up_chance", 0.5 if data["has_5050"] else 1.0),
            max_copies=data.get("max_copies", 7),
            soft_pity_rules=rules,
            spark_pity=data.get("spark_pity"),
        )
    ]


def load_all_configs(config_dir: str = "configs") -> List[BannerConfig]:
    configs: List[BannerConfig] = []
    for path in sorted(Path(config_dir).glob("*.json")):
        with open(path, "r", encoding="utf-8") as f:
            try:
                configs.extend(load_configs_from_dict(json.load(f)))
            except (KeyError, json.JSONDecodeError) as e:
                raise RuntimeError(f"Error loading config file {path.name}: {e}") from e
    return configs
