severity: major

**結論：上一輪的問題大致修好了，但存量漂移「判不了」那一項只補了一半，總表仍會說「已生效」。另有兩條小問題。**

### F1 存量漂移設成只提醒時，核心檢查判不了，總表仍說已生效

severity: major
blocking: 是
依據: repro: python3.14 /tmp/lumos-seat-work/code-開新專案一次帶齊檢查/正確性-sonnet/repro.py /Users/enzo/orca/workspaces/lumos-toolchain/new-project-setup <一個還不存在的沙盒目錄>

```
--- push P2 budget=-1 drift rc=0          (修後)
提醒(drift_check.gate=warn,不擋):這次推送有 1 項判不了(存量漂移檢查)——
  帳: drift-check passed check= old-sentence state= done
  帳: prepush-summary passed  states.drift= passed
  帳: drift-check warned check= None state= None  要處理 0 筆,判不了:超過 -1 秒預算(warn 模式不擋)
   總表 存量漂移: ('active', '最近一次 …;設成只提醒,不會擋')
(修前 59f7715c1 同一支腳本:總表同樣是 'active')
```

引句:「return e.get("gate") == "drift-check" and e.get("state") not in (None, "done")」

- **位置**：`scripts/new_project.py:398`；寫紀錄的那一行在 `scripts/lumos:85183`。
- **原因**：新規則只看紀錄的 `state` 欄。舊句檢查的紀錄有這一欄，c1–c5 與回頭條件那段寫「提醒過」時沒有，所以被當成正常。
- **失敗情境**：專案把漂移檢查設成只提醒，推送時核心檢查超時或 git 失敗，而舊句檢查正常跑完。
    - 掛鉤拿到離開碼 0，彙總寫「沒擋」。
    - 總表照樣說存量漂移已生效。
    - 這違反「判不出要明講，不當成通過」的底線。
- **測試抓不到**：`t_newproj_latest_result_wins` 塞的是帶 `state: timeout` 的假紀錄，這段核心檢查實際上不會寫出這種形狀。
- **同類旁支**：撤除條件那段跑到一半出錯時，寫的「提醒過」也沒有 `state`。這一條只讀了程式，沒重現。
- **歸因：有證據的原有漏查**。修前修後結果相同。修補的說明文字宣稱已涵蓋這一類，實際沒有。
- **重現方式的限制**：超時是把時間預算改成 -1 逼出來的，走的是真實的判不了路徑。

### F2 分級步驟出錯，會連 C#／Kotlin 規則包兩列一起退回

severity: minor
blocking: 否
依據: file: `scripts/lumos:115288`

引句:「return e.get("gate") in ("code-loop", "pitfalls") and e.get("kind") not in _HARMLESS」

- **原因**：`_lint_blocked` 沿用這支函式。分級出錯的紀錄沒有 `blocks` 欄，預設值讓它算成「新增告警被擋」。
- **失敗情境**：代碼審的分級步驟暫時失敗。程式那一行的註解寫明「新增告警閘只看範圍，照跑」，所以規則可能有跑且通過，總表卻說「被擋下、略過或沒查成」。
- **影響方向**：只會少打勾，不會多打勾。
- **歸因：有證據的修復回歸（僅函式層）**。同一筆紀錄丟給 `_lint_blocked`，修前回 `False`，修後回 `True`。整條推送沒實跑。

### F3 舊計劃的條款仍寫「沒擋下就不記治理帳」

severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md:116`

引句:「沒擋下的推送也記(只進本機帳)」

- **不一致處**：那份計劃狀態仍是 doing。它的條款 S2、〈範圍〉（第 63 行）與預期值表（第 143 行）都寫沒擋下時不記治理帳；現在會寫一筆進本機帳。綁定測試的說明改成了「不寫版控帳」，條款本身沒改。
- **為什麼只列 minor** ⚠：它是計劃條款，不是標記過的硬合約。若有人照舊條款改回去，新測試 `t_newproj_push_summary_is_read` 會紅。若編排者把驗收條款視同合約，這條要升 major。
- **歸因：有證據的修復回歸（文件面）**。新測試「沒擋下也記一筆」在修前程式上是紅的，修後是綠的。

---

## 三個問題的回答

### ① 原問題修好了嗎

測法：在小複本上跑修後版本，再只把程式與雲端範本退回修前、保留新測試。

- **修後全過**：`-k t_newproj` 255 過 0 敗，`-k t_prepush_summary` 27 過，`-k t_push_summary` 39 過。

| 案例 | 修前（紅） | 修後 | 判定 |
|---|---|---|---|
| H1 檢查擋下、當掉、沒留結果 | `t_newproj_push_summary_is_read`：各閘仍是 active | 綠 | 已修 |
| H1 三道檢查出錯放行沒紀錄 | `t_newproj_failopen`：7 條紅 | 綠 | 已修（列出的 7 條路徑） |
| H1 分級出錯、舊句檢查超時 | `t_newproj_latest_result`：2 條紅 | 綠 | 塞假紀錄驗的；漂移只補到舊句檢查，見 F1 |
| H2 略過或中性的工作流 | `t_newproj_ci_row`：2 條紅 | 綠 | 已修 |
| H3 雲端建置漏專案、漏語法錯 | `t_newproj_ci_builds`：5 條紅 | 綠 | 假工具層已修；真的 dotnet 與 Gradle 沒跑 |
| H4 檔名帶換行 | `t_newproj_risk_paths_waits`：1 條紅 | 綠 | 已修 |

### ② 正常路徑有沒有弄壞

以下各項在修後綠燈的同幾組測試或直接查證裡成立：

- **沒東西可查**：十道檢查在「範圍是空的」之後照舊已生效。
- **規則包**：代碼審因別的原因擋下時，規則包那列不退回（分級出錯是例外，見 F2）。
- **帳與輸出**：沒擋下的彙總只進本機帳；彙總印出的字不變；提交前出錯不記帳。
- **雲端**：別的工作流略過、我們那支成功時仍算已生效。
- **跳脫**：我直接呼叫跳脫函式，中文、全形標點照原樣，3000 字沒被截斷，換行與 U+2028 有跳脫。

### ③ 新發現在兩版的結果

- **F1**：修前、修後都顯示已生效。
- **F2**：修前不算沒查成，修後算。
- **F3**：修前沒擋下不寫彙總，修後寫本機帳。

## 證據包與圖譜逐條

- **E `Efd5da2dd1c6e`（事件迴圈）、`Ec13ee3166176`（並行）**：不影響。這次改動沒有非同步程式。
- **E `E876b46d7022a`（外部呼叫）**：不影響。修補沒有新增外部呼叫。
- **E `Ef346573f6e5f`（熱路徑）、`Eec3e726527a6`（記憶體）**：沒看到問題。每次推送多一筆約幾百位元組的本機帳，總表仍只讀帳尾 4 MB。沒做大量資料的效能量測。
- **`bound-tests-gate`**：它的硬合約（綁定測試紅就擋）沒被動到，改的只是彙總記帳那段筆記與程式。
- **`lumos-cli-lifecycle`**：重新注入區塊的合約不影響，這次沒碰。
- **`lumos-cli-read`**：搜尋預設排除的合約不影響，沒碰。
- **`guard-kill`**：回傳碼與 JSON 輸出的合約不影響，沒碰。
- **`code-loop守衛main-direct盲區`、`init-force-slug誤用basename`**：不影響。掛鉤只改一行註解，沒動範圍推導與初始化命名。
- **`pitfalls-code-loop`、`reversibility-governance-ledger`**：依 diff 判不影響擋放行，只增加紀錄。這兩篇我沒打開讀。
- **只列名的其餘節點**：沒逐篇讀。
- **新增殘留段、角色卡**：派工內容裡沒有附，略過。

## 沒驗到的範圍

- 沒跑整套測試。
- 沒在真的 GitHub 執行器、dotnet、Gradle 上跑雲端檔。
- 多分支推送中「一個被擋、另一個當掉」時，規則包那列的行為沒驗。
- 推送預演會不會寫進彙總紀錄沒查。
- 不對整體「沒有回歸」做保證。

## 清理

- 複本與沙盒已刪，只留 `repro.py` 供 F1 引用。要重現修前結果，得另開一份 `59f7715c1` 的複本當第一個參數。
- repo 根的未追蹤檔多了一支 `docs/.ledger/kill/…ec704743.jsonl`。我下的指令沒有寫那裡的，我沒動它。
