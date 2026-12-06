import sys

from pydantic import ValidationError

from app.display import (
    DisplayState,
    animate_generation,
    ask_choice,
    render_maze,
    rotate_color,
    show_menu,
)
from app.output import Output
from app.parser import (
    normalize_keys,
    parse_lines,
    validate_config_keys,
)
from mazegen import MazeGenerator

# 設定ファイルの読み込み上限(文字数)。
# /dev/zero のような、終わりのないファイルを渡されても止まるようにする。
MAX_CONFIG_CHARS: int = 1024 * 1024

# ANSIエスケープコード
ERROR: str = "\033[1;91m"    # 太字・明るい赤
WARNING: str = "\033[1;93m"  # 太字・明るい黄
RESET: str = "\033[0m"

CLEAR_SCREEN: str = "\033[2J"
CURSOR_HOME: str = "\033[H"


def print_error(message: str) -> int:
    """エラーメッセージを標準エラー出力し、終了コード1を返す。

    Args:
        message (str): 表示するエラーメッセージ("Error: " は自動で付く)

    Returns:
        int: 終了コード(常に 1)。`return print_error(...)` と書ける。
    """
    print(ERROR + f"Error: {message}" + RESET, file=sys.stderr)
    return 1


def describe_os_error(error: OSError) -> str:
    """OSError から、利用者向けの理由の文字列を取り出す。

    error.strerror は、OSError の作られ方によっては None になるため、
    その場合は例外そのものの文字列を使う。

    Args:
        error (OSError): 発生した例外

    Returns:
        str: 理由を表す文字列(例: "No such file or directory")
    """
    return error.strerror or str(error)


def format_errors(exc: ValidationError) -> str:
    """ValidationError を1行ずつの読みやすい文にする。

    キー名は設定ファイルの表記に合わせて大文字にする
    (例: "  - WIDTH: Input should be a valid integer")。

    Args:
        exc (ValidationError): バリデーションエラーの情報を保持する例外オブジェクト

    Returns:
        str: 各エラーのキー名とメッセージを、改行で連結した文字列
    """
    lines: list[str] = []
    for error in exc.errors():
        msg: str = error["msg"].removeprefix("Value error, ")
        if error["loc"]:
            key = ".".join(str(p) for p in error["loc"]).upper()
            lines.append(f"  - {key}: {msg}")
        else:
            lines.append(f"  - {msg}")
    return "\n".join(lines)


def save_output(generator: MazeGenerator, output: Output) -> None:
    """生成時の警告を表示し、迷路を出力ファイルに保存する。

    Args:
        generator (MazeGenerator): 生成済みの迷路と警告情報を保持するオブジェクト
        output (Output): 迷路をファイルに出力するオブジェクト

    Raises:
        OSError: 出力ファイルに書き込めないとき。
    """
    for message in generator.warnings:
        print(WARNING + f"Warning: {message}" + RESET, file=sys.stderr)
    output.write_output_file(generator)


def interactive_loop(
    generator: MazeGenerator,
    output: Output,
) -> None:
    """迷路を生成して表示し、メニューの選択を終了が選ばれるまで処理する。

    最初の迷路と、メニュー1で再生成した迷路は、アニメーション表示の後に
    出力ファイルへ保存する。途中で Ctrl-C などで中断した場合は、保存しない。

    Args:
        generator (MazeGenerator): 迷路の生成および管理を行うオブジェクト
        output (Output): 生成した迷路の出力および保存を行うオブジェクト

    Raises:
        OSError: 出力ファイルに書き込めないとき。
        RuntimeError: 迷路の描画や経路の計算に失敗したとき。
        EOFError: 入力が閉じられたとき(Ctrl-D など)。
        KeyboardInterrupt: Ctrl-C で中断されたとき。
    """
    state: DisplayState = DisplayState()
    animate_generation(generator, state)
    save_output(generator, output)

    while True:
        show_menu()
        choice: str = ask_choice()

        match choice:
            case "1":  # 新しい迷路を生成
                animate_generation(generator, state)
                save_output(generator, output)
            case "2":  # 最短経路の表示/非表示
                state.show_path = not state.show_path
                sys.stdout.write(CLEAR_SCREEN + CURSOR_HOME)
                print(render_maze(generator, state))
            case "3":  # 壁の色を変更
                rotate_color(state)
                sys.stdout.write(CLEAR_SCREEN + CURSOR_HOME)
                print(render_maze(generator, state))
            case "4":  # 終了
                return
            case _:
                print_error("invalid command.")
                input("Press ENTER to continue...")


def main() -> int:
    """設定ファイルを読み込んで検証し、迷路の生成と対話型メニューを実行する。

    発生しうる例外は、すべてこの関数の中でメッセージに変換する。
    プログラムはクラッシュ(トレースバックの表示)せず、終了コードを返す。

    Returns:
        int: 正常終了(メニューで終了、または Ctrl-D / Ctrl-C)は 0、
        エラー(引数・設定・入出力の不正など)は 1。
    """
    if len(sys.argv) != 2:
        print_error("missing or too many arguments")
        print("Usage: python3 a_maze_ing.py <config_file>", file=sys.stderr)
        return 1

    try:
        with open(sys.argv[1], encoding="utf-8") as file:
            # 上限 + 1 文字まで読み、超えていたら大きすぎるファイルとして断る
            text: str = file.read(MAX_CONFIG_CHARS + 1)
        if len(text) > MAX_CONFIG_CHARS:
            raise ValueError(
                f"config file is too large (limit: {MAX_CONFIG_CHARS} chars)"
            )
        config_data: dict[str, str] = parse_lines(text.splitlines())
        validate_config_keys(config_data)

        # アプリ固有のキーを先に取り出し、残りをライブラリへ渡す
        output_file: str = config_data.pop("OUTPUT_FILE")
        if not output_file:
            raise ValueError("OUTPUT_FILE must not be empty")
        output = Output(output_file)
        generator = MazeGenerator(**normalize_keys(config_data))
    except OSError as error:
        return print_error(f"cannot read config file '{sys.argv[1]}': "
                           f"{describe_os_error(error)}")
    except UnicodeDecodeError as error:  # ValueError のサブクラスなので先に書く
        return print_error(
            f"config file '{sys.argv[1]}' is not valid UTF-8 text "
            f"(invalid byte at position {error.start}). "
            f"Please check that it is a plain text file."
        )
    except ValidationError as error:  # ValueError のサブクラスなので先に書く
        return print_error("invalid configuration:\n" + format_errors(error))
    except ValueError as error:
        return print_error(f"{error}")
    except Exception as error:
        # 想定外の例外でも、トレースバックは出さずにメッセージだけ表示する
        return print_error(f"unexpected failure: {error}")

    try:
        interactive_loop(generator, output)
    except OSError as error:
        return print_error(f"cannot write output file '{output.output_file}'"
                           f": {describe_os_error(error)}")
    except RuntimeError as error:
        return print_error(f"internal error: {error}")
    except (EOFError, KeyboardInterrupt):
        # Ctrl-D / Ctrl-C でも、静かに終了する
        print()
    except Exception as error:
        return print_error(f"unexpected failure: {error}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
