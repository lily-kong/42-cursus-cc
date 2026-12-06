import sys
import time
from dataclasses import dataclass
from typing import TypeAlias

from mazegen import MazeGenerator

# 型エイリアス
Maze: TypeAlias = list[list[int]]
WallMap: TypeAlias = list[list[bool]]
Position: TypeAlias = tuple[int, int]

# 迷路の描画設定
_CELL_WIDTH: int = 3

# ANSIエスケープコード(装飾)
RESET: str = "\033[0m"
BOLD: str = "\033[1m"
DIM: str = "\033[2m"

# ANSIエスケープコード(画面・カーソル操作)
CLEAR_SCREEN: str = "\033[2J"
CURSOR_HOME: str = "\033[H"

# ANSIカラー
GREEN: str = "\033[38;5;46m"
YELLOW: str = "\033[38;5;220m"
RED: str = "\033[38;5;196m"
BLUE: str = "\033[38;5;39m"
PURPLE: str = "\033[38;5;93m"
WHITE: str = "\033[38;5;15m"

# 壁の表示カラーとテーマ名（メニュー3で、この順に切り替わる）
ALL_COLORS: list[tuple[str, str]] = [
    (GREEN, "Green"),
    (YELLOW, "Yellow"),
    (RED, "Red"),
    (BLUE, "Blue"),
]

# 入口・最短経路・出口の表示カラー
START: str = YELLOW
PATH: str = PURPLE
END: str = RED

# 壁の方向を表すビットフラグ(mazegen の Direction と同じ値)
NORTH: int = 0b0001
EAST: int = 0b0010
SOUTH: int = 0b0100
WEST: int = 0b1000

# 描画フレーム間の遅延時間
DELAY: float = 0.03

# 画面を更新するまでのDFSステップ数
REFRESH_INTERVAL: int = 3

# 壁の接続状態に対応するUnicode記号
JUNCTIONS: dict[int, str] = {
    0: " ",
    1: "▀",
    2: "▀",
    3: "▀",
    4: "▄",
    5: "█",
    6: "█",
    7: "█",
    8: "▀",
    9: "▀",
    10: "▀",
    11: "▀",
    12: "█",
    13: "█",
    14: "█",
    15: "█",
}

# 経路の接続方向に対応するUnicode記号
PATH_SYMBOLS: dict[frozenset[Position], str] = {
    frozenset({(-1, 0), (1, 0)}): "▀▀▀",
    frozenset({(0, -1), (0, 1)}): " █ ",
    frozenset({(-1, 0), (0, -1)}): "▀▀ ",
    frozenset({(-1, 0), (0, 1)}): "▀█ ",
    frozenset({(1, 0), (0, -1)}): " ▀▀",
    frozenset({(1, 0), (0, 1)}): " █▀",
}


@dataclass
class DisplayState:
    """画面の表示状態（メニュー操作によって書き換えられる）

    壁の色とテーマ名は color_index から決まる(値を二重に持たないため、
    color_index だけを書き換えればよい)

    Attributes:
        show_path: 最短経路を表示するか
        color_index: ALL_COLORS の何番目の色を使うか
    """
    show_path: bool = False
    color_index: int = 0

    @property
    def wall_color(self) -> str:
        """現在の壁の色(ANSIエスケープコード)を返す

        Returns:
            str: 該当の壁の色を返す
        """
        return ALL_COLORS[self.color_index % len(ALL_COLORS)][0]

    @property
    def theme_name(self) -> str:
        """現在の色のテーマ名を返す

        Returns:
            str: 該当の壁の色の名前を返す
        """
        return ALL_COLORS[self.color_index % len(ALL_COLORS)][1]


def paint(text: str, *styles: str) -> str:
    """文字列にANSIの装飾(色・太字など)を付け、最後に RESET する

    行ごとに RESET することで、前の行の色が次の行に残らないようにする

    Args:
        text (str): 装飾する文字列
        *styles (str): 付ける装飾のエスケープコード(複数可)

    Returns:
        str: 装飾と RESET で挟んだ文字列
    """
    return "".join(styles) + text + RESET


def has_wall(cell: int, direction: int) -> bool:
    """指定された方向にセルの壁があるかどうかを確認する

    Args:
        cell (int): 壁の情報をビットフラグで保持するセルの値
        direction (int): 確認対象の壁の方向を表すビットフラグ

    Returns:
        bool: 指定された方向に壁が存在する場合は True、存在しない場合は False
    """
    return bool(cell & direction)


def build_wall_matrices(
    maze: Maze,
    rows: int,
    cols: int,
) -> tuple[WallMap, WallMap]:
    """水平方向および垂直方向の壁の行列を構築する

    Args:
        maze (Maze): 迷路の各セルの壁情報
        rows (int): 迷路の行数
        cols (int): 迷路の列数

    Returns:
        tuple[WallMap, WallMap]:
        水平方向(rows + 1 行)と垂直方向(cols + 1 列)の壁情報を表す
        2つの真偽値行列
    """
    horizontal: WallMap = [[False] * cols for _ in range(rows + 1)]
    vertical: WallMap = [[False] * (cols + 1) for _ in range(rows)]

    for y in range(rows):
        for x in range(cols):
            cell: int = maze[y][x]

            horizontal[y][x] = has_wall(cell, NORTH)
            horizontal[y + 1][x] = has_wall(cell, SOUTH)

            vertical[y][x] = has_wall(cell, WEST)
            vertical[y][x + 1] = has_wall(cell, EAST)

    return horizontal, vertical


def junction(
    y: int,
    x: int,
    horizontal: WallMap,
    vertical: WallMap,
    rows: int,
    cols: int,
) -> str:
    """壁の交点(格子点)に置く、適切なUnicode記号を返す

    交点に接する上下左右4方向の壁の有無から、記号を選ぶ

    Args:
        y (int): 交点の行位置
        x (int): 交点の列位置
        horizontal (WallMap): 水平方向の壁情報を格納した行列
        vertical (WallMap): 垂直方向の壁情報を格納した行列
        rows (int): 迷路の行数
        cols (int): 迷路の列数

    Returns:
        str: 壁の接続状態に対応するUnicode文字
    """
    north: bool = y > 0 and vertical[y - 1][x]
    east: bool = x < cols and horizontal[y][x]
    south: bool = y < rows and vertical[y][x]
    west: bool = x > 0 and horizontal[y][x - 1]

    mask: int = (
        (1 if north else 0)
        | (2 if east else 0)
        | (4 if south else 0)
        | (8 if west else 0)
    )  # 0 <= mask <= 15

    return JUNCTIONS[mask]


def build_horizontal_line(
    y: int,
    horizontal: WallMap,
    vertical: WallMap,
    rows: int,
    cols: int,
) -> str:
    """指定した行の水平な壁と、交点の記号を並べた1行を作る

    色は付けない(呼び出し側で付ける)

    Args:
        y (int): 描画対象の行位置
        horizontal (WallMap): 水平方向の壁情報
        vertical (WallMap): 垂直方向の壁情報
        rows (int): 迷路の行数
        cols (int): 迷路の列数

    Returns:
        str: 水平な壁を描いた1行の文字列
    """
    line: str = ""
    for x in range(cols + 1):
        line += junction(y, x, horizontal, vertical, rows, cols)

        if x < cols:
            line += (
                "▀" * _CELL_WIDTH if horizontal[y][x] else " " * _CELL_WIDTH
            )

    return line


# 最短経路の描画処理
def build_path_connections(
    path: list[Position],
) -> dict[Position, set[Position]]:
    """経路上の各セルについて、隣接セルへの接続方向を構築する

    Args:
        path (list[Position]): 経路を構成する各セルの座標 (x, y) のリスト

    Returns:
        dict[Position, set[Position]]:
        各セルの座標と隣接セルへの相対的な接続方向 (dx, dy) の集合
    """
    # 経路上の各セルに空の接続方向集合を初期化
    connections_map: dict[Position, set[Position]] = {
        position: set() for position in path
    }

    # 隣接する2つのセル間の接続方向を双方向に登録
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        connections_map[(x1, y1)].add((x2 - x1, y2 - y1))
        connections_map[(x2, y2)].add((x1 - x2, y1 - y2))

    return connections_map


def format_path_symbol(connections: set[Position]) -> str:
    """経路の接続方向に応じた記号を選び、セルの幅に中央揃えする

    Args:
        connections (set[Position]): 隣接セルへの相対的な接続方向の集合

    Returns:
        str: セル幅に合わせて中央揃えした経路記号
        対応する記号がない場合は空白だけの文字列
    """
    return PATH_SYMBOLS.get(frozenset(connections), "").center(_CELL_WIDTH)


def render_maze(
    generator: MazeGenerator,
    state: DisplayState,
) -> str:
    """DOS風のレトロな配色で、見出しと迷路を1つの文字列に描画する

    state.show_path が True の場合だけ、最短経路も描く
    生成の途中でも描ける(ただし最短経路は完成後でないと描けない)

    Args:
        generator (MazeGenerator): 迷路の生成情報を保持するオブジェクト
        state (DisplayState): 描画設定や表示状態を保持するオブジェクト

    Returns:
        str: ANSIエスケープシーケンスによる色や装飾を含む描画結果
        各行は改行で区切る(末尾に改行は付かない)

    Raises:
        RuntimeError: 迷路がまだ生成されていないとき、または経路を
            表示しようとして、出口にまだ到達できないとき
    """
    if not generator.maze:
        raise RuntimeError("The maze has not been generated yet.")

    maze: Maze = generator.maze
    rows: int = generator.height
    cols: int = generator.width
    wall: str = state.wall_color

    # 最短経路が表示されている場合にのみ計算する
    path_connections: dict[Position, set[Position]] = {}
    if state.show_path:
        shortest_path: list[Position] = generator.solve()
        path_connections = build_path_connections(shortest_path)

    info_list: list[tuple[str, str | Position]] = [
        ("SIZE", f"{cols} x {rows}"),
        ("START", generator.entry),
        ("EXIT", generator.exit),
        ("WALL THEME", state.theme_name),
        ("SOLUTION", "VISIBLE" if state.show_path else "HIDDEN"),
    ]
    maze_width = cols * 4 + 1
    label_width = max(len(k + str(v)) for k, v in info_list) + 13
    info_lines = [
        f"│ {k:<14}: {v}".ljust(label_width - 1) + "│"
        for k, v in info_list
    ]

    decorations = {
        "Green":    ["~^~ + ~^~ + ~^~", "/\\*/\\ /\\*/\\ /\\*"],
        "Yellow":   [". * . ___ . * .", "~~ ~~~ ~ ~~~ ~~"],
        "Red":      [".^ /\\^/ * /\\^/ ", "~*~ ^ ~*~ ^ ~*~"],
        "Blue":     ["*. + . * . + .*", "+ .* . + . *. +"],
    }
    front, back = decorations[state.theme_name]
    display_title = ("◆ " + back + " MAZE DISPLAY " + back + " ◆")

    lines = [
        paint((front * 3).center(maze_width), wall),
        paint("A-MAZE-ING".center(maze_width - 2), wall, BOLD),
        paint((back * 3).center(maze_width), wall),
        "",
        paint("MAZE INFORMATION".center(maze_width), wall, BOLD, DIM),

        # 情報リストから項目と値を取得し、リスト内包表記の結果を展開して追加する
        paint(
            ("╭" + "─" * (label_width - 2) + "╮").center(maze_width),
            wall + DIM
        ),
        *[paint(info.center(maze_width), wall, DIM) for info in info_lines],
        paint(
            ("╰" + "─" * (label_width - 2) + "╯").center(maze_width),
            wall + DIM
        ),

        "",
        paint(display_title.center(maze_width), wall, BOLD),
        "",
    ]

    # 水平方向、垂直方向に壁があるか（型は WallMap）
    horizontal, vertical = build_wall_matrices(maze, rows, cols)

    # 迷路の各行を順番に処理
    for y in range(rows):
        # 水平方向の壁を描画
        top: str = build_horizontal_line(y, horizontal, vertical, rows, cols)
        lines.append(paint(top, wall))

        # セルの内容と垂直方向の壁を描画
        middle: str = ""
        for x in range(cols):
            position: Position = (x, y)

            # セルの左側の壁を描画
            middle += paint("█" if vertical[y][x] else " ", wall)

            # セルの内容を描画(入口・出口・最短経路・42・空きの順に優先)
            if position == generator.entry:
                symbol = paint("▀".center(_CELL_WIDTH), START, BOLD)
            elif position == generator.exit:
                symbol = paint("▀".center(_CELL_WIDTH), END, BOLD)
            elif position in path_connections:
                path_symbol = format_path_symbol(path_connections[position])
                symbol = paint(path_symbol, PATH, BOLD)
            elif position in generator.pattern_cells:
                symbol = paint(" " + "▒" * (_CELL_WIDTH - 1), wall)
            else:
                symbol = " " * _CELL_WIDTH
            middle += symbol

        # セルの右側の壁を描画
        middle += paint("█" if vertical[y][cols] else " ", wall)
        lines.append(middle)

    # 迷路の最下部にある水平な壁を描画
    bottom: str = build_horizontal_line(rows, horizontal, vertical, rows, cols)
    lines.append(paint(bottom, wall))

    lines.append(
        paint("■: START", START, BOLD)
        + paint("    ■: END", END, BOLD)
    )

    return "\n".join(lines)


def animate_generation(
    generator: MazeGenerator,
    state: DisplayState,
) -> None:
    """迷路を生成し、その過程をアニメーションで表示する

        迷路の生成処理は MazeGenerator に任せ、
        generate_steps() で生成の進行状況を取得して画面に描画する

        標準出力が端末でない場合は、アニメーションせずに
        迷路を一気に生成し、完成した迷路だけを表示する

        アニメーション中は state.show_path を False にする
        (経路は迷路の完成後にしか計算できないため)

        Args:
            generator (MazeGenerator): 迷路生成オブジェクト
            state (DisplayState): 表示設定
    """
    state.show_path = False

    animate = sys.stdout.isatty()

    for step, _ in enumerate(generator.generate_steps(), 1):
        if not animate or step % REFRESH_INTERVAL:
            continue

        sys.stdout.write(CLEAR_SCREEN + CURSOR_HOME)
        sys.stdout.write(render_maze(generator, state))
        sys.stdout.flush()

        time.sleep(DELAY)

    if animate:
        sys.stdout.write(CLEAR_SCREEN + CURSOR_HOME)

    print(render_maze(generator, state))


def show_menu() -> None:
    """コントロールパネル(メニュー)を表示する"""
    menu: list[str] = [
        BOLD + "[1] " + RESET + "GENERATE NEW MAZE",
        BOLD + "[2] " + RESET + "SHOW / HIDE SHORTEST PATH",
        BOLD + "[3] " + RESET + "CHANGE WALL COLOUR",
        BOLD + "[4] " + RESET + "EXIT PROGRAM",
    ]

    print("\n" + "\n".join(menu) + "\n")
    print(DIM + WHITE + "SYSTEM READY - AWAITING COMMAND" + RESET)


def ask_choice() -> str:
    """ユーザーからメニューの選択内容を入力として受け取る

    Returns:
        str: ユーザーが入力したメニュー選択肢（前後の空白を除去した文字列）

    Raises:
        EOFError: 標準入力が閉じられたとき(Ctrl-D など)
    """
    return input(WHITE + BOLD + "\nSELECT OPTION (1-4) > " + RESET).strip()


def rotate_color(state: DisplayState) -> None:
    """壁の表示色を、ALL_COLORS の次の色に切り替える

    最後の色の次は、最初の色に戻る

    Args:
        state (DisplayState): 現在の表示状態を保持するオブジェクト
            (color_index が書き換えられる)
    """
    state.color_index = (state.color_index + 1) % len(ALL_COLORS)
