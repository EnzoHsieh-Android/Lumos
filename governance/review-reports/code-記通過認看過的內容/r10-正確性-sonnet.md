severity: minor

衝突解法沒有找到弄丟任何一邊保護的地方。找到兩條小問題,都在接主線後另外改的那一處（補抓與守衛測試）。

上一輪沒有重大問題,所以①不適用。

## F1
severity: minor
blocking: 否
引句:「keep = ("-c", "core.hooksPath=/dev/null", "-c", "maintenance.auto=false")」
依據: repro: `python3.14 -B <暫存>/probe.py`（暫存腳本在我的臨時目錄,已刪;步驟見下）
```
git 2.54.0 (Apple Git-157)
say= '' config-hook fired: True fsmonitor fired: False
```
`scripts/lumos` 的 `_review_cover_fetch`:`core.hooksPath=/dev/null` 只關掉掛鉤資料夾那一種掛鉤。git 2.54 起還能用設定檔宣告掛鉤（`hook.<名>.command` 加 `hook.<名>.event`）,這種照樣會跑。

- **重現**:建一個 `--filter=blob:none` 的部分複製,在它的 `.git/config` 設 `hook.probe.command=echo x >> fired`、`hook.probe.event=reference-transaction`,再呼叫 `m._review_cover_fetch(cl,[oid],(),None)`。補抓成功,`fired` 也被寫出來了。
- **影響**:函式說明寫「也不跑原專案的掛鉤」,在這台機器的 git 版本上沒有完全成立。要在原專案自己設了這種掛鉤才會發生;改之前兩種掛鉤本來就都會跑,所以不是倒退。
- **測試**:S45 只放了 `.git/hooks/reference-transaction` 這一種,抓不到。
- **建議**:說明改成只講掛鉤資料夾,或另外把設定檔掛鉤關掉並補一個案例。

## F2
severity: minor
blocking: 否
引句:「if k.arg == "env" and ast.unparse(call.func) not in ("_lens_git", "_lens_git_dl", "_nodehome_git")」
依據: file: `scripts/lumos:99996`
`_lens_git` 的 `env` 是併在現有環境上,所以把 `_lens_git_dl` 加進免查名單,多數情況說得通。但它們還收 `unset=`,兩個一起用就等於從零組環境,守衛看不到。

- **重現**:在我的複本加一支函式,內容是 `_lens_git_dl(root, 'log', '--oneline', '--no-textconv', env={'PATH': '/usr/bin'}, unset=set(os.environ))`。`t_git_entry_env_source_guard` 仍是 142 passed, 0 failed。
- **放鬆了多少**:改之前,這個寫法會因為 `env=` 是字面字典而翻紅。`_lens_git` 原本就有同一個缺口。目前唯一用 `unset=` 組環境的是 `_ReviewCoverBox.git`,另有 `made` 清單盯著。
- **建議**:免查的條件加上「這個呼叫沒帶 `unset=`」,`_ReviewCoverBox.git` 列名放行。

## 派工詞第 4 點兩題必答

**① `_paired_module` 換成 `_sibling_module`:沒有少守任何一種。**

兩版函式本體相同,只差檔名用 f 字串還是 `+` 拼。

| 情況 | 兩版共同的處理 |
|---|---|
| 檔不在、不是一般檔 | `_bundle_read` 丟 ValueError |
| 內容指紋不符、超過 10 MB | 丟 ValueError |
| 編碼或語法壞 | 指紋先擋下;指紋相符才會走到 `compile` |
| 已經載入過、拿到同名的別的模組 | 直接用 `sys.modules` 裡那份,不重驗（兩邊一樣） |
| 載到一半失敗 | `sys.modules` 在 `exec` 成功後才寫入,不留半套 |

- 三個指紋常數和三支檔目前的實際指紋一致。
- `_ss_guard` 照舊接住 ValueError 並轉成「沒掃」。
- 另外兩個呼叫端走的路徑和改之前相同。

**② 掛鉤與各份名單:兩邊加的檔都在。**

- pre-commit 與 post-commit 的 `should_exclude`:消費專案提交工具自裝檔時放行、不記繞過帳;來源 repo 不豁免。兩支都同時列了 `leak_scan_guard.py` 和 `review_cover.py`,`bash -n` 通過。
- `_VENDORED_TOOLKIT`（安裝與拆除共用）、`ANCHOR_FILES`、CI 的 3.9 語法守衛、取 git 路徑守衛、拆除測試的預期清單:兩支都在。
- `anchor verify` 201 個檔全部一致。

**其他（自動合併的交界）**
- 隔離環境拿掉所有 `GIT_` 變數,包含入口設的那幾項。它是新開的空倉庫,沒有取代物件也沒有嫁接檔,所以仍然成立。
- 補抓改用使用者的環境後,入口蓋掉的 `core.fsmonitor=` 會消失。我實跑一次部分複製的補抓,沒有叫起 fsmonitor。
- 手冊那一行拿掉「分段審查」的寫法,符合計劃裡「不支援一段一輪」的要求;拿掉「合併提交」與主線版本一致。
- 放行清單 16 筆:12 筆是治理帳裡 `fix-check` 那一行的隨機流水號,4 筆是證據檔裡抄下來的掃描指紋,理由站得住。

## 證據逐筆
- 誤報: Edd3802720054 理由:`_review_cover_freeze_cmd` 那個開檔用 `with`,有關閉。
- 誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:這次改動沒有 async、執行緒或並行。
- E876b46d7022a（對外呼叫）:補抓有逾時上限與 `GIT_TERMINAL_PROMPT=0`,失敗會把 git 的訊息帶回,無新問題。
- Ef346573f6e5f、Eec3e726527a6（熱路徑、記憶體）:這批材料沒有新增迴圈或大量讀取,無新問題。
- 16 筆已放行的密鑰命中:同意放行。
- 表態記錄:沒有找到可反駁的。

## 圖譜鏡頭（固定席）
- **design-loop（硬合約:處置閘第五步）**:不影響,材料沒改到處置閘。
- **lumos-cli-read（硬合約:search 預設排除 superseded）**:不影響,沒改搜尋。
- **測試假綠形態（硬合約:翻紅釘要有前置斷言）**:符合,新的 S45 掛鉤斷言有「那支掛鉤平常真的會跑」的前置。
- **pitfalls-code-loop、loop-convergence-recording**:不影響,只動到名單、模組載入名稱與補抓。
- **測試執行器**:不影響,沒改執行器。
- **vendored 測試套件假紅（事故）**:不影響,提交前掛鉤名單兩支都列了。
- **canary 記錄未落盤（事故）**:不影響,這批材料沒改記帳寫入。
- **只列名的其餘節點**:沒有逐篇讀;就這批改動的範圍,沒看到被破壞的行為。
- **殘留**:`governance/residual-index.json` 在這個範圍沒有改動;治理帳的殘留問答我沒有另外查,依派工詞所述。

## 有沒有夾帶無關改動
沒有。材料裡非衝突的改動只有三處:補抓函式、host 的 `git` 轉接、守衛測試與 S45 案例,都是接主線後需要的。

## 跑過什麼
- 在自己的複本單支跑:S45、入口環境守衛、隔離環境不吃 git 設定、部署清單、掛鉤名單、取 git 路徑守衛等,未改動的版本都綠。
- 改壞測試:
  - 拿掉 diff-tree 那條補抓的 `keep`,S45 翻紅。
  - 在隔離環境加回使用者的 `GIT_` 變數,結構守衛照綠,但行為測試 `t_cover_freeze_ignores_git_settings` 翻紅,所以不列發現。
- 沒跑整套測試。
- 臨時目錄已刪。

整體最高等級:小問題
