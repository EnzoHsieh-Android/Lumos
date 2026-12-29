severity: minor

這次修補沒找到會擋錯或放錯行為的問題。唯一一項是新版守衛測試有一種旗標寫法看不到。

### F1:雲端流程檔用 bash 預設值寫法帶旗標時,守衛測試照綠

severity: minor
blocking: 否
依據: repro: 把複本 `.github/workflows/ci.yml` 第 299 行的 `--repo .` 後面加上 `${EXTRA:---keep-going}`,再跑 `python3.14 scripts/test_lumos.py -k t_keep_going_marks_hook`
```
python scripts/lumos code-loop check --strict --diff "$BEFORE..$SHA" --at-sha "$SHA" --branch "$BRANCH" --repo . ${EXTRA:---keep-going} || {
$ bash -c 'echo ${EXTRA:---keep-going}'
--keep-going
$ python3.14 scripts/test_lumos.py -k t_keep_going_marks_hook
     1.5s  t_keep_going_marks_hook  (餘裕 119x)
7 passed, 0 failed
```

引句:「got = _ql_re.findall(r"(?<![\w-])--k[a-z-]*", text)」

- **原因:**`:---keep-going` 裡,`--keep` 前面緊接著另一個 `-`,被 `(?<![\w-])` 排除。shell 展開後,雲端實際帶了 `--keep-going`。
- **後果:**那一步在雲端會照掛鉤的方式判端到端驗收,而守衛沒有紅。
- **嚴重度考量:**在流程檔裡這樣寫旗標很少見,我舉不出合理的日常改法會走到這裡,所以只標低。
- **可能修法:**不要用前置排除,改成直接找 `--k[a-z-]*`;現在的流程檔與範本是否因此誤中,我沒有驗。
- **歸因:有證據的修復回歸。**上一版是找叫判定那一行裡有沒有 `"--keep-going"` 子字串,同樣寫在一行時會紅(這點是讀 range-diff 的舊碼推得,沒有另外實跑舊版)。這一版實跑照綠。

## 四題的查證結果

**A. `_in_ci()` 改寫:成立。**
- 從 `d278bd522` 與 `c11c4b595` 各抽出函式本體逐值比對:22 種值、兩個變數的所有組合,輸出 `484 組,不同 0`。值含沒設、空字串、空白、tab 與換行、各種大小寫的 false、`0`、`00`、`no`、`off` 等。
- 它只用到 `os`,在檔頭 `import os` 就匯入了,早於版本檢查呼叫它的地方。
- 改寫是照規則走,不是鑽過去:守衛禁止的是在列名以外的函式用變數名讀環境,現在兩個名字都是字面值。

**B. 接上主線:沒看到互相影響。**
- 掛鉤叫 `code-loop check` 有三處:
  - `--choice-only`(主線新增):不帶 `--keep-going`,分派時提早回傳,不走端到端那一步。
  - 帶範圍的主判定:帶 `--keep-going`,會走端到端那一步。這一處在 `_ck_block` 那段判斷之外,主線的新分支不會讓它被跳過。
  - `--security-only`(推 tag):不帶,不走端到端。
- `_codeloop_e2e_step` 只有一個呼叫端,有傳 `from_hook=keep_going`。
- `_e2e_gate_escape` 兩個呼叫端都有傳。
- `_e2e_gate_evaluate` 另一個呼叫端是人手動跑的 `android-e2e check`,不傳是刻意的。
- `_codeloop_pass_mech` 雖然傳 `keep_going=True`,但同時 `mech_only=True`,會跳過端到端。
- `_in_ci` 其他三個呼叫端只影響版本訊息、回頭重讀的提示、帳的來源欄。`CI=false` 不算雲端後,沒有任何擋下條件變鬆;回頭重讀那句提示反而會多印出來。

**C. 守衛測試:漏網寫法見 F1。**
- 誤擋方面:`--kind`、`--keep-worktree`、`--keep-graph`、`--kubeconfig` 這類開頭相同的合法旗標一旦寫進流程檔,測試會紅,而訊息會說是 `--keep-going`。
- 目前的流程檔與範本沒有這種旗標,而且誤擋當場看得到。計劃也寫明這是取捨,所以我不列為發現。

**D. 依據來源三列:查到的事實都對得上。**
- 把函式換回迴圈變數讀法,`t_env_names_registered` 轉紅,訊息是 `第 232 行(_in_ci)用變數名讀環境`。
- 回頭重讀:`f80352f6e`(2026-10-09)同一個提交改成預設擋下,掛鉤也加上 `--gate`。舊掛鉤沒帶就只提醒,在 `_note_reread_print` 查得到。
- `--keep-going`:`39f0c44e3`(2026-10-14)起掛鉤就帶,當時要主程式認得才帶;`8c8b7d30a`(2026-12-22)起固定帶。

## 配對案例(在 `c11c4b595` 的複本裡逐支跑)

| 測試 | 結果 |
|---|---|
| `t_in_ci_values` | 44 passed, 0 failed |
| `t_env_names_registered` | 22 passed, 0 failed |
| `t_keep_going_marks_hook` | 7 passed, 0 failed |
| `t_e2e_cloud_env_real_push` | 3 passed, 0 failed |
| `t_e2e_cloud_result_unchanged` | 24 passed, 0 failed(125.6 秒,執行器提示時間餘裕不足 3 倍) |

**固定席筆記:**這次修補只動 `_in_ci` 的寫法、守衛測試和計劃文字,沒看到會破壞清單上任何一組合約(合約測試閘、guard kill、讀取指令、測試假綠、安裝生命週期、代碼審相關)。那些合約綁的測試我沒有逐支跑。

**未驗範圍:**
- 沒跑全套測試,沒查 GitHub 上的 CI。
- 沒在真的雲端環境跑過。
- 沒用舊版 Python 實跑版本檢查那條路。
- 主線改動只查了跟這份改動相關的呼叫點,沒有重審。

我自己那層暫存目錄 `/tmp/lumos-seat-work/code-端到端驗收推送時照判/正確性-sonnet` 已刪除,repo 本身沒有改動。
