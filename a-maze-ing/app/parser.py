MUST_KEYS: list[str] = [
    "WIDTH",
    "HEIGHT",
    "ENTRY",
    "EXIT",
    "OUTPUT_FILE",
    "PERFECT",
]
CUSTOM_KEYS: list[str] = ["SEED", "ALGORITHM"]


def validate_config_keys(config_data: dict[str, str]) -> None:
    """テキストから読み込んだKeyが足りているか、余計なものがないかチェック

    Args:
        config_data (dict[str, str]): textから読み込んだ情報の辞書型データ。

    Raises:
        ValueError: 余計な値や値が足りない場合にエラーを出力する。
    """
    missing_keys: list[str] = []
    unknown_keys: list[str] = []

    for key in MUST_KEYS:
        if key not in config_data:
            missing_keys.append(key)

    allowed_keys: set[str] = set(MUST_KEYS) | set(CUSTOM_KEYS)
    for key in config_data:
        if key not in allowed_keys:
            unknown_keys.append(key)

    errors: list[str] = []
    if missing_keys:
        errors.append(
            f"Missing required keys: {', '.join(missing_keys)}"
        )
    if unknown_keys:
        errors.append(
            f"Unknown keys: {', '.join(unknown_keys)}"
        )
    if errors:
        raise ValueError("\n".join(errors))


def parse_lines(lines: list[str]) -> dict[str, str]:
    """KEY=VALUE形式の行を辞書に変換する。

    Args:
        lines: 読み込んだテキストを行ごとに分割したリスト。

    Raises:
        ValueError: 書式が正しくない場合や、キー・値が空の場合。

    Returns:
        読み取ったキーと値の辞書。
    """
    raw: dict[str, str] = {}
    for number, line in enumerate(lines, start=1):
        line = line.strip()
        if line == "" or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"line {number}: expected KEY=VALUE")

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key == "" or value == "":
            raise ValueError(
                f"line {number}: KEY and VALUE must not be empty"
            )
        if key in raw:
            raise ValueError(
                f"line {number}: duplicate key '{key}'"
            )
        raw[key] = value
    return raw


def normalize_keys(config_data: dict[str, str]) -> dict[str, str]:
    """設定データのキーをすべて小文字に変換する。

    Args:
        config_data (dict[str, str]): テキストから読み込んだ辞書データ

    Returns:
        dict[str, str]: Keyをのアルファベットを小文字にして返す。
    """
    normalized_data: dict[str, str] = {}
    for key, value in config_data.items():
        normalized_key = key.lower()
        normalized_data[normalized_key] = value

    return normalized_data
