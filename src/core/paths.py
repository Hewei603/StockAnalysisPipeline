from pathlib import Path


def project_root() -> Path:
    return Path(__file__).parent.parent.parent


def data_dir() -> Path:
    return project_root() / "data"


def outputs_dir() -> Path:
    return data_dir() / "outputs"


def cache_dir() -> Path:
    return data_dir() / "cache"


def logs_dir() -> Path:
    return data_dir() / "logs"


def manifests_dir() -> Path:
    return data_dir() / "manifests"


def paper_trading_dir() -> Path:
    return data_dir() / "paper_trading"
