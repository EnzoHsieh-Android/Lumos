severity: minor

## E1 重下指令遇到開頭是 `-` 的 --responsibility 照貼會失敗
severity: minor
blocking: 否
file: `scripts/lumos:36417`(cmd_new 的 redo 組裝,在 diff 的 `if missing:` 區塊)
1. 輸入:`lumos new system X --responsibility=-負責這一塊 --code nope.py`(`=` 寫法讓開頭 `-` 能過 argparse)。
2. 走到 `redo += ["--responsibility", responsibility]`。重下指令印成兩個分開的 token:`--responsibility -負責這一塊`。
3. 使用者照貼會被 argparse 當成另一個選項。我跑 `lumos new system X --responsibility "-負責這一塊的程式規則不管畫面"`,得到 `擋下:argument --responsibility: expected one argument`。印出來的「可照貼」指令因此跑不起來。
4. shlex 引號不會改變這點,因為問題在 argparse 的切分。要避開就得輸出 `--responsibility=<值>` 這個寫法。
5. 測試 ⑤ 只用了不以 `-` 開頭的值,抓不到這個情況。
6. 只有開頭是 `-` 的 responsibility 會碰到,實務上少見,所以標 minor。⚠ 我沒量到實際發生頻率。
引句:「                redo += ["--responsibility", responsibility]」

其餘我走過但沒發現問題的輸入:
- 中文與空白節點名稱:`shlex.quote` 處理得了。
- 同一支缺檔給兩次:`missing` 會列兩次,不影響結果。
- `missing` 先收、之後遇到非 missing 錯誤就提早 return:`missing` 不會一次講完,但訊息仍然對。
- 全部不存在:重下指令不帶 `--code`,行為正確。
- low-after-impl 事件:
  - 位置在 `if greens:` 區塊內,只有這條分支會記。
  - `_gate_event_or_warn` 的 `hard`、`nodes` 參數都存在,簽名吻合。
  - `[:300]` 只截 detail,不影響判定。
- `_append_about_code_value`:`env.notes.get(rel)` 在 5290 等處已有先例,`_n is None` 也有擋。
- `with_kind` 預設 False:既有兩值呼叫端不受影響。
- 補法文字行的輸出順序:第 3 步後接 `_STUB_VALUE_HINT`,第 4 步後接重跑提醒,最後才記事件,順序正確。
- 本次實作和計劃範圍 2、3 的未來形狀沒有衝突。

## 固定席筆記判定
沒附固定席節點(鏡頭計算超時),不必逐條答。本分支 diff 沒改 `governance/residual-index.json`,也沒有新增殘留段。

## manifest 判定(1 條 claim,lint:ruff)
這是誤報,不是真隱患。
- `scripts/test_lumos.py` 新增的註解行含 EN DASH(「S1–S3」),只出現在註解與字串文字裡,不影響執行。
- 該檔其他地方已有 94 行含同一字元,是既有慣例。
- `lumos lint-new --diff` 已含 RUF 類別、rc0、clean。
- repo 的 ruff 設定檔裡沒有 `RUF00` 相關的規則或忽略。

最嚴重 severity:minor;blocking 共 0 條
