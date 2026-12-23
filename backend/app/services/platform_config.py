from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

PLATFORM_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "platform.yml"
CATEGORY_ALIASES = {"reverse": "reverse-engineering"}


class CategoryConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=r"^[a-z][a-z0-9-]{1,31}$")
    label: str = Field(min_length=2, max_length=60)
    id_prefix: str = Field(pattern=r"^[A-Z]{2,5}$")
    description: str = ""
    order: int = Field(ge=1)


class DifficultyConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=2, max_length=20)
    points: int = Field(gt=0, le=100000)
    per_category: int = Field(ge=1, le=100)


class LimitsConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flag_max_length: int = Field(ge=32, le=2000)
    username_min_length: int = Field(ge=3, le=32)
    username_max_length: int = Field(ge=3, le=64)
    password_min_length: int = Field(ge=8, le=128)
    page_size_default: int = Field(ge=1, le=100)
    page_size_max: int = Field(ge=1, le=200)
    scoreboard_limit: int = Field(ge=1, le=1000)

    @model_validator(mode="after")
    def validate_limits(self) -> "LimitsConfig":
        if self.page_size_default > self.page_size_max:
            raise ValueError("page_size_default tidak boleh lebih besar dari page_size_max.")
        if self.username_min_length > self.username_max_length:
            raise ValueError("username_min_length tidak boleh lebih besar dari username_max_length.")
        return self


class PlatformConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    categories: list[CategoryConfig]
    difficulties: dict[str, DifficultyConfig]
    difficulty_order: list[str]
    limits: LimitsConfig

    @model_validator(mode="after")
    def validate_platform(self) -> "PlatformConfig":
        if len({c.key for c in self.categories}) != len(self.categories):
            raise ValueError("Key kategori harus unik.")
        if len({c.id_prefix for c in self.categories}) != len(self.categories):
            raise ValueError("Prefix ID kategori harus unik.")
        if len({c.order for c in self.categories}) != len(self.categories):
            raise ValueError("Urutan kategori harus unik.")
        if set(self.difficulties) != set(self.difficulty_order):
            raise ValueError("difficulty_order harus memuat semua difficulty, tidak lebih dan tidak kurang.")
        if len(set(self.difficulty_order)) != len(self.difficulty_order):
            raise ValueError("difficulty_order tidak boleh berisi duplikat.")
        return self

    @property
    def sorted_categories(self) -> list[CategoryConfig]:
        return sorted(self.categories, key=lambda c: c.order)

    @property
    def category_map(self) -> dict[str, CategoryConfig]:
        return {c.key: c for c in self.categories}

    def difficulty_points(self, difficulty: str) -> int:
        return self.difficulties[difficulty].points

    def resolve_category_key(self, value: str) -> str:
        """Resolve a CLI-friendly category alias to its configured key."""
        return CATEGORY_ALIASES.get(value, value)

    @property
    def max_points(self) -> int:
        per_category = sum(
            self.difficulties[d].points * self.difficulties[d].per_category
            for d in self.difficulty_order
        )
        return per_category * len(self.categories)


@lru_cache
def load_platform_config(path: str | None = None) -> PlatformConfig:
    config_path = Path(path) if path else PLATFORM_CONFIG_PATH
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)
    if not isinstance(raw, dict):
        raise ValueError("platform.yml harus berupa mapping YAML.")
    return PlatformConfig.model_validate(raw)
