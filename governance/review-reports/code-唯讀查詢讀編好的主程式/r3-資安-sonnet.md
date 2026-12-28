severity: clean

沒有發現可利用的安全問題,所以沒有逐條發現,也沒有歸因行。以下是查過的內容。

**三類**
- **①提示注入:** 已看,無。掛鉤只改了 lumos 的找法,沒有新的自由文字進派工詞或附加段。
- **②讀寫與執行越界:** 已看,無。
  - 載入編好的程式前,仍會查資料夾與 `code` 是不是自己的、別人能不能寫、是不是捷徑、大小有沒有超過上限,再驗指紋。這輪拿掉的只是資料夾名字前綴這個先行條件,內容指紋照驗。
  - 查詢清單比對新舊兩版共 234719 組輸入,0 組不同,沒有放寬。
  - `trusted_box` 有兩處行為變了:`mkdir` 或 `chmod` 失敗、但資料夾本身可信時,現在會繼續用。資料夾是捷徑或權限 0777 時,仍然拒絕。
  - 六支掛鉤的改動逐字相同,修補沒有動它們。
  - 安裝時一律重換捷徑:走到這一步的 `~/.local/bin/lumos` 一定是已驗過或剛建的捷徑。換的只是捷徑本身,指到的檔不動。
  - 改動行裡沒看到密鑰或信箱。
- **③一步就能繞過的守衛:** 已看,無。交棒那一刻按 Ctrl-C、啟動檔壞掉、舊版 Python 走入口,行為都符合預期。
- **技術棧資安條款(R15、R16、R18):** `marshal.loads` 只讀自己可信資料夾裡、指紋相符的內容。改動的程式沒有 shell 插值。
- **pitfalls 的資源類 E 項:** 我看到的開檔處都用 `with`,沒有資安意義。棧別檢核題屬併發、資源類,不在本席範圍。

**三問**

跑法:在自己臨時目錄的 `--shared` 部分取出複本,修前是 `ef1e09c6`,修後是 `321c4ccb`;測試都經指定的 `lockf` 鎖。

**① 原問題的修復效果有何行為證據**

症狀 1(走不到要測處的測試)已修復:
- 修前測試寫的是 `_Runpy.…`,但修前的類別名已經是 `Runpy`(`shared_build.py:78`)。把那一行接到修前的共用模組後載入,得到 `NameError name '_Runpy' is not defined`;改成 `Runpy` 則載入成功。
- `-k t_query_launch_broken_falls_back`:修前 `9 passed, 0 failed`(照樣全綠),修後 `10 passed, 0 failed`。多的一格是確認替換的函式真的被叫到。

症狀 2(改壞了測試仍全綠):整批改壞版本我沒有重跑,**未判定**。只核對了上面提到的清單比對與 `trusted_box` 兩處刪改。

**② 修補處的正常、錯誤與相鄰呼叫路徑:下列項目仍成立**

修後版本各支測試:

| 測試 | 結果 |
|---|---|
| `t_query_launch_rejects_bad_build` | 29 passed, 0 failed |
| `t_query_launch_hooks_bypass` | 59 passed, 0 failed |
| `t_query_launch_only_listed` | 18 passed, 0 failed |
| `t_query_launch_install_cycle` | 53 passed, 0 failed |
| `t_query_launch_trust_matches_main` | 7 passed, 0 failed |

另外把 HOME 指到臨時目錄,實際跑 `install`:
- 全新安裝後,捷徑指到入口檔,六支掛鉤都回原檔。
- `~/.local/share` 改成 0777 再裝,捷徑換回原檔。
- 使用者自己串的兩層捷徑,重裝後外層改指入口檔,中間那個捷徑原封不動。
- 用 `/usr/bin/python3`(3.9.6)跑入口,`--help` 正常。
- 快取裡放兩個名字不合規的假資料夾,查詢照常,並另存一份 `shared-…`。

**③ 新發現的案例在修前、修後的結果**

本席沒有新發現,不適用。

**看過的檔**

材料與派工:
- `brief3.md`、`r3extra.md`、`seat-sec.md`
- `python-idioms/SKILL.md`(前 150 行)
- `r3-repair.patch`、`r3-repair-binding.json`
- `r3-snapshot.patch`:分段讀;帳本、卷證 JSON 的長行有截斷,六支掛鉤相同的差異以雜湊比對

`r3-snapshot.patch` 涵蓋的檔:
- 說明文件:`ARCHITECTURE.md`、`ONBOARDING.md`、`RELEASING.md`、`docs/command-reference.md`、`docs/指令參考.md`
- 帳本與卷證:`docs/.ledger/` 各檔、`governance/anchors/` 各檔、`governance/rel-cascade/` 那支、`governance/replay/…/verdict.json`、`governance/reread-verdicts/` 各檔
- 圖譜筆記:計劃、`hook信任邊界`、`lumos-cli-lifecycle`、`lumos-deinit`、`查詢啟動檔`、`測試共用主程式`
- 掛鉤:`check-graph-sync.py`、`deploy-verify-hook.py`、`dispatch-lens-hook.py`、`impact-hook.py`、`lumos-entry-hook.py`、`stop-lint-hook.py`
- 主程式與模組:`scripts/lumos`、`scripts/query_launch.py`、`scripts/shared_build.py`
- 測試:`test_009_deinit_remove.py`、`test_019_impact_hook.py`、`test_query_launch.py`、`test_shared_build.py`
- 技能檔:`07-安裝維運.md`、`reference.md`

材料以外:`governance/review-reports/唯讀查詢讀編好的主程式/量測腳本.txt`,以及現行 `scripts/lumos` 裡同步掛鉤與可信資料夾檢查的段落。

臨時目錄已用指定的那行指令刪除。
