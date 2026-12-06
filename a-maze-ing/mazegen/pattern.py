PATTERN_42: tuple[str, ...] = (
    "X...XXX",
    "X.....X",
    "XXX.XXX",
    "..X.X..",
    "..X.XXX",
)

PATTERN_WIDTH: int = len(PATTERN_42[0])
PATTERN_HEIGHT: int = len(PATTERN_42)

PATTERN_CENTER: tuple[int, int] = (3, 2)

# 42の上下左右に1セルずつ余白を取る
MIN_WIDTH: int = PATTERN_WIDTH + 2
MIN_HEIGHT: int = PATTERN_HEIGHT + 2


def cells_42(width: int, height: int) -> set[tuple[int, int]]:
    """「42」を構成する(完全に閉じた)セルの座標を返す。

    Args:
        width: 迷路の幅。
        height: 迷路の高さ。

    Returns:
        (x, y) の集合。迷路が小さすぎて収まらない場合は空集合。
    """
    if width < MIN_WIDTH or height < MIN_HEIGHT:
        return set()

    # 小数点切り捨て
    offset_x = width // 2 - PATTERN_CENTER[0]
    offset_y = height // 2 - PATTERN_CENTER[1]

    result = set()
    for row, line in enumerate(PATTERN_42):
        for col, char in enumerate(line):
            if char == "X":
                result.add((offset_x + col, offset_y + row))
    return result
