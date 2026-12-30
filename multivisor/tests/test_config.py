from multivisor.multivisor import load_config


def test_load_config_preserves_literal_percent_signs(tmp_path):
    config = tmp_path / "multivisor.conf"
    config.write_text("[global]\nname = Progress 100%\n", encoding="utf-8")

    assert load_config(config)["name"] == "Progress 100%"
