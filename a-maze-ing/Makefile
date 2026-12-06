PYTHON	= python3
MAIN	= a_maze_ing.py
CONFIG	= config.txt

all: run

# 依存パッケージのインストール (flake8, mypy, テスト, ビルド用ツール)
install:
	$(PYTHON) -m pip install flake8 mypy pytest build "pydantic>=2"

# 通常実行: python3 a_maze_ing.py config.txt
run:
	$(PYTHON) $(MAIN) $(CONFIG)

# pdb (標準デバッガ) で実行
debug:
	$(PYTHON) -m pdb $(MAIN) $(CONFIG)

# キャッシュ類の削除 (.whl / .tar.gz はルートの成果物なので消さない)
clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache build dist *.egg-info

# 課題指定の lint
lint:
	flake8 .
	mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

# より厳しいチェック
lint-strict:
	flake8 .
	mypy . --strict

# dist/ に出来た成果物をリポジトリのルートへコピーする
package:
	$(PYTHON) -m build
	cp dist/*.whl .

# Makefileのコマンドであることを示す
.PHONY: all install run debug clean lint lint-strict package