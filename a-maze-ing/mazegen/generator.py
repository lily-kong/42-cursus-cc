import random
from collections import deque
from enum import IntFlag
from typing import Any, TypeAlias, Generator

from .maze_param import MazeParams, Position
from .pattern import MIN_HEIGHT, MIN_WIDTH, cells_42

# 型エイリアス
Maze: TypeAlias = list[list[int]]
VisitedMap: TypeAlias = list[list[bool]]


class Direction(IntFlag):
    """迷路の方向をビットフラグで管理する列挙型。

    各方向には異なるビット値が割り当てられており、
    ビット演算によって複数の方向を組み合わせたり、
    特定の方向を判定したりできる。

    Attributes:
        N: 北方向を表すビットフラグ。
        E: 東方向を表すビットフラグ。
        S: 南方向を表すビットフラグ。
        W: 西方向を表すビットフラグ。
    """
    N = 0b0001
    E = 0b0010
    S = 0b0100
    W = 0b1000

    @property
    def delta(self) -> Position:
        """方向に応じた移動量 (dx, dy) を返す。

        Returns:
            Position: 方向への移動量
        """
        return _DELTAS[self]

    @property
    def opposite(self) -> "Direction":
        """反対方向を返す。

        Returns:
            Direction: 反対方向の方角
        """
        return _OPPOSITES[self]


# 方角へ移動するための移動量を示した辞書データ
_DELTAS: dict[Direction, Position] = {
    Direction.N: (0, -1),
    Direction.E: (1, 0),
    Direction.S: (0, 1),
    Direction.W: (-1, 0),
}

# 反対方角の辞書データ
_OPPOSITES: dict[Direction, Direction] = {
    Direction.N: Direction.S,
    Direction.E: Direction.W,
    Direction.S: Direction.N,
    Direction.W: Direction.E,
}

# keyへ移動した時、NESWのどこに移動するか
_LETTERS: dict[Position, str] = {
    (0, -1): "N",
    (1, 0): "E",
    (0, 1): "S",
    (-1, 0): "W",
}


class MazeGenerator:
    """迷路生成のクラス

    各セルは整数で表し、1のビットが「壁」を示す。
    (N=1, E=2, S=4, W=8)。maze[y][x] で参照する。

    Attributes:
        params: コンストラクタ引数で受け取ったデータ。
        width: 迷路の幅(セル数)。
        height: 迷路の高さ(セル数)。
        entry: 迷路のスタート地点の座標(x, y)。
        exit: 迷路のゴール地点の座標(x, y)。
        seed: ランダムで使用するSeed値。
        rng: ランダム関数。
        maze: 迷路の盤面。
        pattern_cells: 42を描画する壁情報。
        warnings: 警告文を保存する。
    """

    ALL_WALLS: int = 0b1111
    MIN_LOOPS: int = 2

    def __init__(self, **data: Any) -> None:
        """ジェネレーターを初期化する。

        パラメータはキーワード引数、または ** で展開した辞書で渡す。
        値は型変換できれば文字列でもよい("20" → 20)。

        Keyword Args:
            width (int): 迷路の幅(セル数)。必須。
            height (int): 迷路の高さ(セル数)。必須。
            seed (int): 乱数のシード。省略すると自動で決まり self.seed に入る。
            entry (tuple[int, int]): 入口の座標 (x, y)。省略すると左上。
            exit (tuple[int, int]): 出口の座標 (x, y)。省略すると右下。
            perfect (bool): 完全迷路にするか。省略するとFalse（非完全迷路）。
            algorithm (str): 迷路生成に使用するアルゴリズム。DFSとPRIMの二通り。

        Raises:
            ValueError: パラメータが不正なとき、または未知のキーがあるとき
                (pydantic の ValidationError は ValueError のサブクラス)。
        """
        self.params: MazeParams = MazeParams.model_validate(data)

        self.seed: int = (
            self.params.seed
            if self.params.seed is not None
            else random.randrange(2**32)
        )

        self.width: int = self.params.width
        self.height: int = self.params.height
        self.entry: Position = self.params.entry
        self.exit: Position = self.params.exit
        self.rng = random.Random(self.seed)
        self.algorithm: str = self.params.algorithm
        self.maze: Maze = []
        self.warnings: list[str] = []
        self.pattern_cells: set[Position] = cells_42(self.width, self.height)
        if not self.pattern_cells:
            self.warnings.append(
                f"The '42' pattern cannot be drawn: the maze is too small "
                f"(minimum {MIN_WIDTH}x{MIN_HEIGHT} cells). "
                f"Generating without it."
            )

    def generate(self) -> Maze:
        """迷路を生成し、整数の二次元配列で返す。

        呼ぶたびに新しい迷路になる。同じシードで同じ迷路を再現したい
        場合は、新しいインスタンスを作って最初の generate() を呼ぶ。
        generate_steps()を最後まで動かせば、迷路が生成され、戻り値
        として返すことができる。

        Returns:
            Maze: 各セルの壁をビットで表した二次元配列。
        """
        for _ in self.generate_steps():
            pass
        return self.maze

    def generate_steps(self) -> Generator[None, None, Maze]:
        """迷路を生成し、整数の二次元配列で返す。

        呼び出す度に、1ステップずつ迷路の作成を行う。
        完成後に迷路の二次元配列を返す。

        Yields:
            Generator[None, None, Maze]: yield途中の戻り値、sendで受け取りなし。最後にMazeリストを返す。
        """
        self.maze = [
            [self.ALL_WALLS for _ in range(self.width)]
            for _ in range(self.height)
        ]

        # 訪問状態を管理する配列。42のセルは最初から訪問済みにする。
        visited: VisitedMap = [
            [(x, y) in self.pattern_cells for x in range(self.width)]
            for y in range(self.height)
        ]

        if self.algorithm == "DFS":
            yield from self._dfs(visited)
        else:
            yield from self._prim(visited)

        # 非完全迷路を作成する場合、追加で壁を壊す。
        if not self.params.perfect:
            yield from self._braid()

        return self.maze

    def _dfs(
        self,
        visited: VisitedMap
    ) -> Generator[None, None, None]:
        """深さ優先探索で壁を取り除く。

        スタート地点から、まだ通っていない壊して良い壁をランダムに壊す。
        すべてが訪問済みになるまで順番に破壊し、完全迷路を作成する。

        Args:
            visited (VisitedMap): 訪問済みを管理する二次元配列データ。

        Yields:
            Generator[None, None, None]: yield途中の戻り値、sendで受け取り、処理後の戻り値なし。
        """
        start_x, start_y = self.entry
        visited[start_y][start_x] = True

        stack: list[Position] = [(start_x, start_y)]
        while stack:
            # stackの一番後ろにある座標を削除せずに取り出す。
            x, y = stack[-1]

            candidates: list[Direction] = []
            for direction in Direction:
                dx, dy = direction.delta
                if self._is_inside(x + dx, y + dy):
                    if not visited[y + dy][x + dx]:
                        candidates.append(direction)

            if not candidates:
                stack.pop()
                continue

            direction = self.rng.choice(candidates)

            dx, dy = direction.delta
            next_x: int = x + dx
            next_y: int = y + dy

            # 壁を壊す
            self._remove_wall(x, y, direction)

            visited[next_y][next_x] = True
            stack.append((next_x, next_y))
            yield

    def _prim(self, visited: VisitedMap) -> Generator[None, None, None]:
        """プリム法で壁を取り除く。

        訪問済みの領域と、その外側をつなぐ壁(フロンティア)を持ち、
        そこからランダムに1枚選んで壊しながら領域を広げる。

        Args:
            visited: 訪問済みかどうかの二次元配列(42のセルは True)。

        Yields:
            Generator[None, None, None]: yield途中の戻り値、sendで受け取り、処理後の戻り値なし。
        """
        frontier: list[tuple[int, int, Direction]] = []

        def add_walls(x: int, y: int) -> None:
            for direction in Direction:
                dx, dy = direction.delta
                if self._is_inside(x + dx, y + dy):
                    if not visited[y + dy][x + dx]:
                        frontier.append((x, y, direction))

        start_x, start_y = self.entry
        visited[start_y][start_x] = True
        add_walls(start_x, start_y)

        while frontier:
            index = self.rng.randrange(len(frontier))

            # 対象の値を末尾に移動させる。
            tmp = frontier[index]
            frontier[index] = frontier[-1]
            frontier[-1] = tmp
            # 末尾の値を取り出す。
            x, y, direction = frontier.pop()

            dx, dy = direction.delta
            next_x: int = x + dx
            next_y: int = y + dy
            if visited[next_y][next_x]:
                continue  # すでに別の壁から到達済み

            self._remove_wall(x, y, direction)
            visited[next_y][next_x] = True
            add_walls(next_x, next_y)
            yield

    def _braid(self) -> Generator[None, None, None]:
        """行き止まりを潰してループを作り、非完全迷路にする。

        完全迷路(DFS)ができた後に、壁を追加で壊す。
        1. 行き止まりのセルから、隣へ通じる壁を1枚壊す。
        2. ただし 3x3 の開けた領域ができる壁は壊さない。
        3. ループが MIN_LOOPS 個に満たなければ、壁をさらに壊す。

        Yields:
            Generator[None, None, None]: yield途中の戻り値、sendで受け取り、処理後の戻り値なし。
        """
        dead_ends: list[Position] = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if self._is_dead_end(x, y)
        ]
        self.rng.shuffle(dead_ends)

        for x, y in dead_ends:
            # 他の行き止まりを潰したときに、一緒に解消済みかもしれない
            if self._is_dead_end(x, y):
                if self._open_dead_end(x, y):
                    yield

        # MIN_LOOPSに達していない場合、追加で壊せる壁を壊す。
        yield from self._ensure_loops(self.MIN_LOOPS)

    def _is_dead_end(self, x: int, y: int) -> bool:
        """壁が3枚閉じている(出入口が1つだけの)セルか判定する。

        Args:
            x (int): 判定対象のx軸の座標。
            y (int): 判定対象のy軸の座標。

        Returns:
            bool: 壁が三枚閉じている場合Trueを返す
        """
        return bin(self.maze[y][x]).count("1") == 3

    def _dead_end_candidates(self, x: int, y: int) -> list[Direction]:
        """セル (x, y) から壊せる壁(隣が範囲内で、42でない方向)を返す。

        Args:
            x (int): 判定対象のx軸の座標。
            y (int): 判定対象のy軸の座標。

        Returns:
            list[Direction]: 壊せる方向の壁リスト
        """
        candidates: list[Direction] = []
        for direction in Direction:
            dx, dy = direction.delta
            next_x: int = x + dx
            next_y: int = y + dy
            # 壊そうとしている方角に壁があるか、bit演算で求める。
            # 範囲内か42を壊さないかの両方を判断。
            if (
                self.maze[y][x] & direction
                and self._is_inside(next_x, next_y)
                and (next_x, next_y) not in self.pattern_cells
            ):
                candidates.append(direction)
        return candidates

    def _open_dead_end(self, x: int, y: int) -> bool:
        """行き止まり (x, y) の壁を1枚壊す。

        Args:
            x (int): 対象のx軸の座標。
            y (int): 対象のy軸の座標。

        Returns:
            bool: 壁を壊せたらTrue
        """
        candidates: list[Direction] = self._dead_end_candidates(x, y)
        self.rng.shuffle(candidates)

        # 壊せるリストのうち、一つだけ壊す。壊せたらTrueを返す。
        for direction in candidates:
            if self._try_remove_wall(x, y, direction):
                return True
        return False

    def _ensure_loops(
        self,
        minimum: int
    ) -> Generator[None, None, None]:
        """独立したループが minimum 個以上になるまで壁を壊す。

        maze_paramsの最小サイズ制限により、必ず minimum 個のループが作れる

        Args:
            minimum (int): 最低限必要な独立したループ数

        Yields:
            Generator[None, None, None]: yield途中の戻り値、sendで受け取り、処理後の戻り値なし。
        """
        loops: int = self._count_loops()
        if loops >= minimum:
            return

        # 追加で壁を破壊できる候補。x, y, 壊せる方向
        walls: list[tuple[int, int, Direction]] = []
        for y in range(self.height):
            for x in range(self.width):
                for direction in (Direction.E, Direction.S):
                    dx, dy = direction.delta
                    next_x: int = x + dx
                    next_y: int = y + dy
                    if (
                        self.maze[y][x] & direction
                        and self._is_inside(next_x, next_y)
                        and (x, y) not in self.pattern_cells
                        and (next_x, next_y) not in self.pattern_cells
                    ):
                        walls.append((x, y, direction))
        self.rng.shuffle(walls)

        for x, y, direction in walls:
            if loops >= minimum:
                break
            if self._try_remove_wall(x, y, direction):
                loops += 1
                yield

    def _count_loops(self) -> int:
        """独立したループの数(通路の数 - セル数 + 1)を返す。

        Returns:
            int: 独立したループの数
        """
        free_cells: int = self.width * self.height - len(self.pattern_cells)
        passages: int = 0
        for row in self.maze:
            for cell in row:
                if not cell & Direction.E:
                    passages += 1
                if not cell & Direction.S:
                    passages += 1
        return passages - free_cells + 1

    def _try_remove_wall(self, x: int, y: int, direction: Direction) -> bool:
        """3x3 の開けた領域ができない場合だけ、壁を壊す。

        Args:
            x (int): 判定対象のX軸の座標。
            y (int): 判定対象のX軸の座標。
            direction (Direction): 判定対象の座標からの方角。

        Returns:
            bool: 壁を壊しても3X3ができない場合は、壁を壊してTrueを返す。
        """
        dx, dy = direction.delta
        next_x: int = x + dx
        next_y: int = y + dy
        old_current: int = self.maze[y][x]
        old_next: int = self.maze[next_y][next_x]

        self._remove_wall(x, y, direction)

        # 3*3の開けた領域ができる場合は、壁をもとに戻してFalseを返す。
        if self._creates_open_area(x, y, next_x, next_y):
            self.maze[y][x] = old_current
            self.maze[next_y][next_x] = old_next
            return False
        return True

    def _creates_open_area(self, ax: int, ay: int, bx: int, by: int) -> bool:
        """セル a, b を含む 3x3 のブロックに、開けた領域があるか調べる

               x=0 x=1 x=2 x=3 x=4 x=5           x=0 x=1 x=2 x=3 x=4 x=5 x=6
              ┌───┬───┬───┬───┬───┬───┐        ┌───┬───┬───┬───┬───┬───┬───┐
         y=0  │   │   │   │   │   │   │    y=0 │   │   │   │   │   │   │   │
              ├───┼───┼───┼───┼───┼───┤        ├───┼───┼───┼───┼───┼───┼───┤
         y=1  │   │ * │ * │ * │ * │   │    y=1 │   │ * │ * │ * │ * │ * │   │
              ├───┼───┼───┼───┼───┼───┤        ├───┼───┼───┼───┼───┼───┼───┤
         y=2  │   │ * │ * │ * │ * │   │    y=2 │   │ * │ * │ B │ * │ * │   │
              ├───┼───┼───┼───┼───┼───┤        ├───┼───┼───┼───┼───┼───┼───┤
         y=3  │   │ * │ A │ B │ * │   │    y=3 │   │ * │ * │ A │ * │ * │   │
              ├───┼───┼───┼───┼───┼───┤        ├───┼───┼───┼───┼───┼───┼───┤
         y=4  │   │ * │ * │ * │ * │   │    y=4 │   │ * │ * │ * │ * │ * │   │
              ├───┼───┼───┼───┼───┼───┤        ├───┼───┼───┼───┼───┼───┼───┤
         y=5  │   │ * │ * │ * │ * │   │    y=5 │   │   │   │   │   │   │   │
              ├───┼───┼───┼───┼───┼───┤        └───┴───┴───┴───┴───┴───┴───┘
         y=6  │   │   │   │   │   │   │
              └───┴───┴───┴───┴───┴───┘
        上記左図の x(1 ~ 2), y(1 ~ 3)、右図 x(1 ~ 3), y(1 ~ 2)
        の6個のセルを最左上部として、全部に壁がないか確認する。

        Args:
            ax (int): 壁を破壊するセルのX軸の座標。
            ay (int): 壁を破壊するセルのY軸の座標。
            bx (int): もう一つの壁を破壊するセルのX軸の座標。
            by (int): もう一つの壁を破壊するセルのY軸の座標。

        Returns:
            bool: 3x3ができている場合Trueを返す。
        """
        left_low: int = max(max(ax, bx) - 2, 0)
        left_high: int = min(min(ax, bx), self.width - 3)
        top_low: int = max(max(ay, by) - 2, 0)
        top_high: int = min(min(ay, by), self.height - 3)

        for top in range(top_low, top_high + 1):
            for left in range(left_low, left_high + 1):
                if self._is_open_block(left, top):
                    return True
        return False

    def _is_open_block(self, left: int, top: int) -> bool:
        """左上が (left, top) の 3x3 の内側の壁が、すべて無いか判定する。

        Args:
            left (int): 3x3の壁判定のx軸の座標。
            top (int): 3x3の壁判定のy軸の座標。

        Returns:
            bool: 3x3にの内側に壁がなかったらTrueを返す。
        """
        for y in range(top, top + 3):
            for x in range(left, left + 3):
                cell: int = self.maze[y][x]
                # 東 → と 南 ↓ のみを確認すればよい。また外側の壁の判定は不要。
                if x < left + 2 and cell & Direction.E:
                    return False
                if y < top + 2 and cell & Direction.S:
                    return False
        return True

    def _is_inside(self, x: int, y: int) -> bool:
        """座標が迷路の範囲内か判定する。

        Args:
            x (int): 対象のx軸座標。
            y (int): 対象のy軸座標。

        Returns:
            bool: 迷路の範囲内であればTrueを返す。
        """
        return 0 <= x < self.width and 0 <= y < self.height

    def _remove_wall(self, x: int, y: int, direction: Direction) -> None:
        """隣接する2セルの間の壁を両側から取り除く。

        Args:
            x (int): 対象のx軸座標。
            y (int): 対象のy軸座標。
            direction (Direction): 対象の座標から、どの方角の壁を壊すか。
        """
        dx, dy = direction.delta
        next_x: int = x + dx
        next_y: int = y + dy

        self.maze[y][x] &= ~int(direction)
        self.maze[next_y][next_x] &= ~int(direction.opposite)

    def solve(self) -> list[Position]:
        """入口から出口までの最短経路を、セルの座標のリストで返す。

        Returns:
            入口と出口を含む (x, y) のリスト。

        Raises:
            RuntimeError: generate() の前に呼んだとき。迷路生成途中に呼び出されたとき。
        """
        if not self.maze:
            raise RuntimeError("Call generate() first.")

        parent: dict[Position, Position | None] = {self.entry: None}
        queue: deque[Position] = deque([self.entry])

        while queue:
            x, y = queue.popleft()
            if (x, y) == self.exit:
                break
            for direction in Direction:
                if self.maze[y][x] & direction:
                    continue
                dx, dy = direction.delta
                neighbor: Position = (x + dx, y + dy)
                if neighbor not in parent:
                    parent[neighbor] = (x, y)
                    queue.append(neighbor)

        # 迷路生成途中呼び出し等でゴールにたどり着けなかった場合。
        if self.exit not in parent:
            raise RuntimeError(
                "The exit is not reachable yet: "
                "call solve() after generation has finished."
            )
        path: list[Position] = []
        current: Position | None = self.exit
        while current is not None:
            path.append(current)
            current = parent[current]
        path.reverse()
        return path

    def solve_letters(self) -> str:
        """最短経路を N / E / S / W の文字列で返す。

        Returns:
            str: 最短経路の文字列
        """
        path: list[Position] = self.solve()
        directions: list[str] = []

        for i in range(len(path) - 1):
            current_x, current_y = path[i]
            next_x, next_y = path[i + 1]

            dx: int = next_x - current_x
            dy: int = next_y - current_y

            direction = _LETTERS[(dx, dy)]
            directions.append(direction)

        return "".join(directions)
