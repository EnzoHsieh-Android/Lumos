severity: minor

整體判斷：沒有跨層直呼，也沒有自創工具函式。`run_inproc` 沿用既有的 `_cd_cli_inproc`，沒另寫一套。有兩處輕微不對齊，都是 minor。

### F1 新增的 `_ppds_harness` 與既有 `_ppfb_harness` 是兩份近乎相同的假掛鉤場景
severity: minor
blocking: no
引句:「def _ppds_harness(name):」
佐證 file: `scripts/test_lumos.py:88712`（新）、`scripts/test_lumos.py:140321`（既有 `_ppfb_harness`）
依據: file: `scripts/test_lumos.py:140321`

- 兩者做的事一樣：用 `_sc_setup` 建場景，放假的 `scripts/test_lumos.py`，記參數到 repo 外的檔，建假的自主迴圈測試，再包一層 `push`。
- 新那份的差別只有三處：`FAKE_KEYS_RC` 環境變數、`push(base, head, **env)` 的簽名、沒有 `app/main.py`。
- `_ppfb_harness` 的 docstring 寫「同 t_prepush_docs_and_light_run_subset 的假執行器」。這個專案本來就有「複製一份假執行器」的先例，所以不算引入新做法，只是又多一份。
- 若要完全對齊，應讓兩者共用同一個建場景函式，簽名差異用參數吸收。

### F2 通用的 `run_inproc` 依賴 contract-diff 專屬命名與說明的 `_cd_cli_inproc`
severity: minor
blocking: no
引句:「rc, out = _cd_cli_inproc(full, dict(_os.environ), cwd or _os.getcwd(), err=err)」
佐證 file: `scripts/test_lumos.py:176`（`run_inproc`，放在 `run` 旁）、`scripts/test_lumos.py:199689`（`_cd_cli_inproc`）
依據: file: `scripts/test_lumos.py:199689`

- 重用既有函式是對的，鄰居 `_cd_run` 也是這樣包。
- 但 `_cd_` 前綴與 docstring 仍寫「contract-diff 這條路徑不裝訊號處理函式,所以不存訊號」。現在它已是全部 lumos 子指令共用的入口，名字與說明沒跟著泛化。
- `run_inproc` 的 docstring 另外列了「choice-points、spec-gate 等不要走這裡」。這條限制只寫在呼叫端，沒寫在 `_cd_cli_inproc` 自己的說明裡。
- 錯誤處理另有一處小差異：`_android_adv` 原本帶 `timeout=60`，改成 `run_inproc` 後沒有這個逾時。`_cd_run` 的程序內版本本來也沒有，所以和該鄰居一致，只是和原寫法不同。

### 三問結論
1. **分層與依賴方向**：新碼放在測試總檔裡。`run_inproc` 緊鄰 `run`，依賴的是同檔較後面的 `_cd_cli_inproc`，方向與 `_cd_run` 同類。`_ppds_harness` 放在它被呼叫的測試前，跟 `_ppfb_harness` 同型。只有 F2 提到的命名歸屬問題。
2. **命名與錯誤處理**：`expect_rc` 的 `AssertionError` 訊息格式與 `run` 完全一致。`_android_adv` 丟掉原本的逾時（F2）。`t_run_inproc_matches_subprocess`、`_ppds_harness` 的命名都符合 `t_*` 與 `_縮寫_harness` 慣例。
3. **第二種做法**：沒有自創同功能的新工具。`ci.yml` 的矩陣與 `SHARD_TOTAL` 沿用既有的雙處同改寫法。`WHY:` 行的格式與鄰居一致。唯一接近的是 F1 的近乎重複場景。

不對齊共 2 條,其中 major 0 條
