from mazegen import MazeGenerator

MIN_LEN: int = 1
MAX_LEN: int = 255


class Output:
    """生成された迷路と経路情報をファイルへ出力するクラス。

    Attributes:
        output_file: 出力先ファイル名。
    """

    def __init__(self, output_file: str) -> None:
        """Output インスタンスを初期化する。

        Args:
            output_file: 出力先ファイルのパス。文字数は MIN_LEN 以上
                MAX_LEN 以下である必要がある。

        Raises:
            ValueError: output_file の文字数が許容範囲外の場合。
        """
        if len(output_file) < MIN_LEN or len(output_file) > MAX_LEN:
            raise ValueError(
                f"OUTPUT_FILE must be {MIN_LEN} to {MAX_LEN} characters long "
                f"(got {len(output_file)})"
            )

        self.output_file = output_file

    def build_output_text(self, generator: MazeGenerator) -> str:
        """出力ファイルの内容を文字列で返す。

        形式(すべての行は改行で終わる):
        1. 迷路: 1セル=16進1桁、1行=迷路の1段
        2. 空行
        3. 入口の座標 "x,y"
        4. 出口の座標 "x,y"
        5. 入口から出口までの最短経路(N / E / S / W の文字列)

        Args:
            generator: generate() 済みの MazeGenerator。

        Returns:
            出力ファイルの内容。

        Raises:
            RuntimeError: generate() の前に呼んだとき。
        """
        if not generator.maze:
            raise RuntimeError("Call generate() first.")

        lines: list[str] = [
            "".join(f"{cell:x}" for cell in row) for row in generator.maze
        ]
        lines.append("")
        lines.append(f"{generator.entry[0]},{generator.entry[1]}")
        lines.append(f"{generator.exit[0]},{generator.exit[1]}")
        lines.append(generator.solve_letters())

        return "\n".join(lines) + "\n"

    def write_output_file(self, generator: MazeGenerator) -> None:
        """self.output_file に、迷路を書き出す。

        Args:
            generator: generate() 済みの MazeGenerator。

        Raises:
            OSError: ファイルを書き出せないとき(呼び出し側で処理する)。
            RuntimeError: generate() の前に呼んだとき。
        """
        text: str = self.build_output_text(generator)

        # newline="\n" で、OS によらず行末を \n に固定する
        with open(self.output_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
