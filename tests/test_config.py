from src.config import PROJECT_ROOT, load_config


def test_paths_are_absolute_and_inside_project():
    config = load_config()
    for path in config["paths"].values():
        assert path.is_absolute()
        assert PROJECT_ROOT in path.parents


def test_logging_level_is_set():
    assert load_config()["logging"]["level"] in {"DEBUG", "INFO", "WARNING", "ERROR"}
