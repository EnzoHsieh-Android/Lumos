severity: major

**審完了：有 4 條 major，全都是總表說「✅ 已生效」，實際上那道檢查沒查到東西、剛擋下，或後來沒跑成。** 另有 4 條 minor。審的版本是 `f218b7ad`。

**收尾有一件事沒做完，要請編排者處理。** 我照指示刪自己的臨時目錄，但被工具的刪除保護擋下（它是本會談的工作目錄），我沒有繞過。目錄約 4.2 GB，查到開著它的只有我這個會談自己的 shell 和指令：

```
/tmp/lumos-seat-work/code-開新專案一次帶齊檢查/通才-sonnet
```

## 發現

### F1 專案已有自己的建置設定檔時，分析器沒裝上，總表仍寫已生效
severity: major
blocking: 是
依據: repro: 臨時專案先放自己的 `Directory.Build.props` 與 `.editorconfig`，跑 `lumos init --new --stack csharp`，提交含 `System.DateTime.Now.ToString()` 的 `Clock.cs` 後推送，再跑 `lumos enforcement`

```
  · Directory.Build.props 已經有了,沒動
  · .editorconfig 已經有了,沒動
  新增告警閘:沒有新增的告警(跑了 2 條檢查命令…)
✅ 已生效(真的查過東西,而且放行)
   C# 分析器 — 最近一次 2026-12-25 16:36
```

引句:「_put(cx.core, cx.root, "Directory.Build.props", _tpl("csharp", "Directory.Build.props"), say)」

- **位置**：`scripts/new_project.py` 的 `_write_analyzers`（第 117 行起）。
- **原因**：兩支設定檔已存在就跳過，分析器套件與規則等級都沒進專案。但分析檢查的宣告照寫，建置照跑、沒有告警，就留下通過紀錄。
- **後果**：總表宣稱會抓「本地時鐘、沒帶文化的轉字串」，實際上兩個都放過。
- **對照**：雲端檢查檔已存在時有點名缺什麼，這兩支沒有。這次推送最後被另一道「回頭重讀」擋下，跟分析器無關。

### F2 存量漂移剛擋下這次推送，總表同一次寫已生效
severity: major
blocking: 是
依據: repro: 用小程式把前半段（c1–c5）換成「記一筆 blocked 並回 1」，其餘照跑 `cmd_drift_check`，再呼叫 `mod.rows`

```
舊句檢查:這次改到 1 支程式檔,沒有名稱消失
drift rc 1
A 存量漂移 active 最近一次 2026-12-25 16:36
帳: gate=drift-check kind=blocked (HARNESS-1) 之後又一筆 kind=passed (HARNESS-1)
```

引句:「_push_gate(_saw("drift-check", "code_files", state="done"), "drift_check"), ("gate:drift", "key:drift_check", "known:drift-check")),」

- **原因**：`cmd_drift_check`（`scripts/lumos:84927` 一帶）跑兩半，各記各的帳。後半的舊句檢查沒事就寫 `passed, state=done`，不管前半有沒有擋。總表只認後面這筆。
- **限制**：重現時前半段是我假造的擋下，沒有造出真的 c1 違規。
- **修法方向**：整道的結果合併後才記通過。

### F3 通過之後又沒檢查、出錯放行或擋下，總表一直停在舊的已生效
severity: major
blocking: 是
依據: repro: 在已有秘密掃描通過紀錄的專案，再記一筆 `secret-scan skipped`，重算總表

```
A 秘密掃描 active 最近一次 2026-12-25 16:36
B-後來那次沒檢查 秘密掃描 active 最近一次 2026-12-25 16:36
```

引句:「got = [e for e in self.events() if e.get("attempt_id") and match(e)]」

- **原因**：`evidence` 先篩出通過紀錄再取最後一筆，後來的 `skipped`、`blocked` 或自動放行全看不到。只有設定檔或工具檔清單改了才會失效。
- **情境**：gitleaks 壞掉，或 lint 命令跑不動而走自動放行，之後每次推送都沒查，總表仍打勾，而且寫「最近一次」某個舊時間。
- **跟條款的關係**：計劃的 S4 要求跳過、出錯放行不列已生效；「先通過、後跳過」這個順序沒被擋到。
- **修法方向**：先取這道檢查最近一次推送的紀錄，不分結果，是通過才算。

### F4 一支程式檔都沒有，「每支檔有家」仍寫已生效
severity: major
blocking: 是
依據: repro: 空資料夾跑 `lumos init --stack csharp,kotlin`，提交、首次推送，看總表與本機帳

```
✅ 已生效(真的查過東西,而且放行)
   每支檔有家 — 最近一次 2026-12-25 16:31
{"gate": "nodehome-check", "kind": "passed", "note": "這次推送:新違規 0 條", "checked": 55}
```

引句:「extra = {} if staged else {"checked": len(changes)}」

- **原因**：`checked` 是所有改到的檔數，包含工具檔、設定檔、筆記，不是需要有家的程式檔數。
- **後果**：上面那 55 支沒有一支是專案的程式。只改文件的推送也一樣會打勾。
- **修法方向**：改記實際判過的程式檔數，0 就不算。「代碼審判定」的 `last_files` 同樣數全部檔案，一併看。

### F5 清單本來就在，仍印「這次新增了敏感路徑清單」
severity: minor
blocking: 否
依據: repro: 在已有 `.lumos/risk-paths.json` 且有提交的專案再跑一次 `lumos init --new --stack csharp`

```
  · .lumos/risk-paths.json 已經有了,沒動
  這個資料夾已經有提交:這次新增了敏感路徑清單,照既有規則第一次推送會被判成最高級,要先過代碼審
```

引句:「這個資料夾已經有提交:這次新增了敏感路徑清單」

- `_init_new_project` 只看有沒有 `HEAD`，沒看這次有沒有寫這支檔。使用者會以為下次推送要過代碼審。

### F6 清單有內容，總表卻說「空的」
severity: minor
blocking: 否
依據: file: `scripts/new_project.py:310`

引句:「清單現在是 {'、'.join(p for p in paths if p.endswith('/**')) or '空的'},對不對要人答」

- 使用者把清單改成 `{"paths": ["src/Billing/*.cs"]}`、Q1 還沒結時，不以 `/**` 結尾的樣式全被濾掉，印「清單現在是 空的」。要人判斷清單對不對，給的卻是錯的內容。

### F7 雲端檢查檔的開頭註解沒講清楚哪些檢查雲端不跑
severity: minor
blocking: 否
依據: file: `configs/new-project/ci/head.yml:3`

引句:「# 抓不到的:ast-grep 與 detekt 的規則只在本機跑;沒有建置檔時只會警告」

- 註解說用 `--no-verify` 跳過的東西「在這裡會被抓到」。但 `tail.yml` 沒有每支檔有家、規格閘、裁判簽名、介面契約、Room 守衛。
- 計劃的範圍是刻意只放這幾道，問題在註解讓人以為都補得到。

### F8 每次開場都算一次專案總表，算完丟掉
severity: minor
blocking: 否
依據: repro: 同一個中型 repo（拿掉工具庫標記檔）跑新舊兩版 `lumos enforcement --json`

```
新版 real 3.60  user 1.80  sys 0.73
舊版 real 2.34  user 1.35  sys 0.46
```

引句:「proj, cx = mod.rows(_new_project_core(), _enforcement_root(repo), layers={r["layer"]: r["status"] for r in rows})」

- 開場掛鉤 `lumos-entry-hook.py` 只讀 `rows`，不讀 `project`。新版仍會走訪整棵樹、搜 git、讀資安登記。
- 掛鉤有逾時上限，超過就整段防護提醒靜默消失。大專案上離上限多遠我沒量。
- 上面只各量一次，機器又忙，秒數只看量級。
- **修法方向**：`--json` 時另外用旗標要求才算專案段。

## 證據包逐條
- **`Ec2651169a147`（資源）**：`誤報: Ec2651169a147 理由:_local_events_tail 用 with 開檔，讀取上限 4 MB，出錯路徑也會關閉`
- **`Efd5da2dd1c6e`、`Ec13ee3166176`（事件迴圈、並行）**：不適用，新增碼是同步命令列程式。
- **`E876b46d7022a`（外部呼叫）**：`_blobs_now` 的 git 呼叫有 5 秒逾時，逾時回「判不出」。
- **`Eec3e726527a6`（記憶體）**：帳尾有上限；CI 帳是整支讀進來再取末行，量小，不另報。
- **`Ef346573f6e5f`（熱路徑）**：表態記「已滿足」，但開場掛鉤這條路沒算到，見 F8。

## 固定席筆記逐條

| 節點 | 判定與理由 |
|---|---|
| `lumos-cli-lifecycle`（重注入保留標記外內容） | 不影響。`_reinject_all` 本身沒改，初始化抽函式後分流條件與原本相同。 |
| `lumos-cli-read`（搜尋濾掉 superseded） | 不影響，沒碰搜尋。 |
| `bound-tests-gate` | 不影響擋下邏輯；只在放行後多記一筆本機帳。 |
| `guard-kill`（回傳碼與 JSON 純淨） | 不影響，沒碰這支。 |
| `pitfalls-code-loop` | 不影響判定。新閘名 `code-loop-check` 跟審查留痕用的名字分開。 |
| `Issues/code-loop守衛main-direct盲區` | 不影響。掛鉤算範圍沒改，起點裁切不作用在代碼審判定。 |
| `Issues/init-force-slug誤用basename` | 不影響。`_init_slug` 照原順序：`--name`、既有圖譜、資料夾名。 |
| `測試假綠形態` | **沒驗**。測試在另一包，我沒開，也沒跑任何測試。 |
| 其餘只列名的節點 | 沒逐篇打開。治理帳新增的三組本機帳配對都限非擋下事件，看 diff 沒有改到判定讀者。 |

## 其他沒涵蓋的
- **測試品質我沒審**，上面各條也沒有對照既有測試是否會紅。
- **原 repo 有兩個未追蹤項目**：`docs/.ledger/governance/` 下一支帳檔和本輪審查報告資料夾。時間點看起來是派工時產生的，我沒動。
