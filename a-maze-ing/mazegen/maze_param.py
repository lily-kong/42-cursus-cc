from typing import Any, TypeAlias

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from .pattern import cells_42

# 型エイリアス
Position: TypeAlias = tuple[int, int]

# 巨大すぎる迷路でメモリ不足や処理時間の問題を防ぐため上限を設ける。
MAX_SIZE: int = 1000


class MazeParams(BaseModel):
    """迷路生成のパラメータを保持・検証するイミュータブルなモデル。

    必須項目は width と height のみで、未指定の座標や文字列形式の座標を
    正規化し、迷路サイズや入口・出口の妥当性を検証する。

    Attributes:
        width: 迷路の横幅（1 以上 MAX_SIZE 以下）。
        height: 迷路の高さ（1 以上 MAX_SIZE 以下）。
        entry: 迷路の入口座標 (x, y)。
        exit: 迷路の出口座標 (x, y)。
        seed: 乱数シード。未指定の場合は None。
        perfect: 完全迷路（ループのない迷路）にする場合は True。
        algorithm: PRIMかDFSを選択できる。選択がなかった場合、DFSが設定される。
    """
    # フィールドに指定されていない値はErrorにする。Instance作成後のメンバ変更を禁止。
    model_config = ConfigDict(frozen=True, extra="forbid")

    width: int = Field(ge=1, le=MAX_SIZE)
    height: int = Field(ge=1, le=MAX_SIZE)
    entry: Position
    exit: Position
    seed: int | None = None
    perfect: bool = False
    algorithm: str = "DFS"

    @field_validator("algorithm", mode="before")
    @classmethod
    def validate_algorithm(cls, value: Any) -> str:
        """アルゴリズム名を検証し、大文字に統一する。

        Args:
            value: 指定されたアルゴリズム名。

        Returns:
            DFS または PRIM。

        Raises:
            ValueError: DFS または PRIM 以外が指定された場合。
        """
        if value is None:
            return "DFS"

        if not isinstance(value, str):
            raise ValueError("ALGORITHM must be a string")

        algorithm = value.strip().upper()

        if algorithm not in ("DFS", "PRIM"):
            raise ValueError(
                f"Invalid ALGORITHM '{value}'. Choose DFS or PRIM"
            )
        return algorithm

    @model_validator(mode="before")
    @classmethod
    def fill_default_positions(cls, data: Any) -> Any:
        """entry や exit が未指定（None）の場合にデフォルト座標を補完する。

        Args:
            data: バリデーション前の入力データ。辞書以外はそのまま返す。

        Returns:
            未指定の entry / exit にデフォルト値（左上 (0, 0) と右下
            (width - 1, height - 1)）を設定したデータ、または元のデータ。
        """
        if not isinstance(data, dict):
            return data

        filled: dict[str, Any] = dict(data)

        if filled.get("entry") is None:
            filled["entry"] = (0, 0)

        if filled.get("exit") is None:
            try:
                # 設定ファイル経由だと "20" のような文字列なので int() する
                width = int(filled["width"])
                height = int(filled["height"])
            except (KeyError, TypeError, ValueError):
                return filled  # width/height の誤りは各フィールドが報告する
            filled["exit"] = (width - 1, height - 1)

        return filled

    @field_validator("entry", "exit", mode="before")
    @classmethod
    def split_position(cls, value: Any) -> Any:
        """カンマ区切りの座標文字列を整数タプルに変換する。

        Args:
            value: 検証対象の座標値。文字列の場合は 'x,y' 形式を想定する。

        Returns:
            変換後の (x, y) タプル、または文字列以外の入力値。

        Raises:
            ValueError: 文字列がカンマ区切りの2要素でない、または整数に変換できない場合。
        """
        if not isinstance(value, str):
            return value

        parts = value.split(",")
        if len(parts) != 2:
            raise ValueError("must be written as 'x,y' (e.g. 0,0)")

        try:
            return (int(parts[0]), int(parts[1]))
        except ValueError:
            raise ValueError("x and y must be integers (e.g. 0,0)") from None

    @model_validator(mode="after")
    def check_positions(self) -> "MazeParams":
        """入口と出口の座標が迷路の範囲内で、互いに異なり、'42' パターンと重ならないか検証する。

        Returns:
            検証を通過した自身のインスタンス。

        Raises:
            ValueError: 座標が範囲外、entry と exit が同一、または '42' パターンと重複する場合。
        """
        positions: tuple[tuple[str, Position], ...] = (
            ("entry", self.entry),
            ("exit", self.exit)
        )

        for name, (x, y) in positions:
            if not (0 <= x < self.width and 0 <= y < self.height):
                raise ValueError(
                    f"{name.upper()} {x},{y} is outside the maze "
                    f"(valid: x 0-{self.width - 1}, y 0-{self.height - 1})"
                )

        if self.entry == self.exit:
            raise ValueError("entry and exit must be different")

        pattern: set[Position] = cells_42(self.width, self.height)

        for name, position in positions:
            if position in pattern:
                raise ValueError(
                    f"{name.upper()} {position[0]},"
                    f"{position[1]} is inside the '42' "
                    "pattern; choose another cell"
                )
        return self

    @model_validator(mode="after")
    def check_board_size(self) -> "MazeParams":
        """非完全迷路を生成するのに十分な盤面サイズがあるか検証する。

        Returns:
            検証を通過した自身のインスタンス。

        Raises:
            ValueError: perfect が False で、幅・高さの最小値が 2 未満、または総セル数が 6 未満の場合。
        """
        too_small = (
            min(self.width, self.height) < 2
            or self.width * self.height < 6
        )
        if not self.perfect and too_small:
            raise ValueError(
                "PERFECT=False needs WIDTH and HEIGHT of at "
                "least 2, and at least 6 cells in total"
            )
        return self
