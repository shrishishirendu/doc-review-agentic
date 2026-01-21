from pathlib import Path
import yaml


def load_profile(profile_name: str) -> dict:
    profiles_dir = Path(__file__).resolve().parent.parent / "profiles"
    profile_path = profiles_dir / f"{profile_name}.yaml"
    if not profile_path.exists():
        raise ValueError(f"Profile '{profile_name}' not found at {profile_path}")
    with profile_path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}
