# Research File Integrity

A small, dependency-free Python CLI for recording and checking the integrity of experiment outputs, datasets and AI-generated artifacts. It detects added, removed and modified files using SHA-256. It runs locally and sends no data over the network.

## Quick start

Requires Python 3.9+ (no packages to install).

```sh
python integrity.py snapshot ./outputs ./manifest.json
python integrity.py verify ./outputs ./manifest.json
python integrity.py verify ./outputs ./manifest.json > verification.json
```

Store the manifest **outside** the scanned directory. Snapshots never overwrite an existing manifest. Verification exits with 0 for a match, 1 for differences and 2 for errors. The JSON output lists added, removed and modified relative file paths.

Use a quiescent directory (stop any writers first). This tool rejects symbolic links and Windows reparse points encountered in the scanned tree. It does not record empty directories, permissions or timestamps. A manifest is not a digital signature; protect it independently from modification. This is an initial release, not a security boundary against a malicious concurrent writer. Tested on Linux; Windows testing is pending.

## Tests

```sh
python -m unittest discover -s tests -v
```

## 日本語

研究データ・AI生成物・実験成果物の改変、追加、削除をSHA-256で検出するローカルCLIです。Python標準ライブラリのみで動作します。外部通信はありません。

`snapshot` で記録、`verify` で照合します。記録ファイルは対象フォルダの外に置いてください。既存の記録は上書きしません。終了コードは一致が0、差分ありは1、エラーは2です。検証中に対象ファイルが更新されないようにしてください。空フォルダ、権限、タイムスタンプは比較対象外です。マニフェスト自体は別途保護してください。Windowsでの動作確認は未実施です。

## License

MIT
