severity: minor

## 對照紀錄與發現

總結:修補的四處(`newline=""`、`_kotlin_str_lit`、`_CHOICE_INFECT_WHY` 登記、`_infect_head_moved`)都沒有引入新的第二種做法或跨層直呼。只有一條 minor。

## A1 `_infect_head_moved` 比對 HEAD 的做法,跟同一條 choice-kill 流程開頭不同款
severity: minor
blocking: 否
- file: `scripts/lumos`(`d9f43b1f2` 版)。
  - 修補處在 83077-83079,`_infect_head_moved` 呼叫 `_git_head(self.rr)`,再跟 `str(self.head)` 比。
  - 同一條流程的 `_choice_kill_base` 在 81988 起、約 82003 行,做的是同一件事(被讀版本是不是現在的 HEAD),用的是 `_lens_full_sha(rr, "HEAD")`。
  - `_lens_full_sha` 定義在 73234,走 `_lens_git`,並驗證結果是完整 40 碼。
- 既有做法在哪:
  - `_git_head` 定義在 22409,另外有 8 個呼叫端(例如 17723、21045、24294)。所以修補沒有引入新 helper,只是在 `_lens_full_sha` 之外選了另一個既有的。
  - 這個位置的上下文是 `self.head`。`_choice_kill_base` 保證 `at_sha == _lens_full_sha(rr, "HEAD")`,所以兩者語意等價。
- 失敗場景:我沒找到會算錯的輸入。
  - 修補前的版本有 `timeout=30`,`_git_head` 沒有。git 卡死時觀測階段不會被這一步擋住。這點只能從讀碼推論,沒有重現。
  - 流程裡兩種做法並存,維護者要記兩套行為。
- 建議:要對齊的話,改成 `now = _lens_full_sha(self.rr, "HEAD")`。這樣跟 `_choice_kill_base` 同款,也會驗是完整 40 碼。維持現狀也不會做出錯的行為。
- 歸因:未判定。這是修補選哪個既有 helper 的取捨,沒有行為差異可以兩版實跑對照。
- 引句:「now = _git_head(self.rr)」

## 已驗的正向主張(同一案例證據)

**① `newline=""` 與 repo 慣例一致**
- claim:新增的四處 `newline=""`(`apply_compile` 讀、寫,`restore` 寫回,`_choice_file_text`)沒有造成同一條路徑的兩套讀寫。
- 證據:
  - choice 這一側的身分 `old`、節點偏移都來自 git blob 位元組(`scripts/lumos:81170-81247` 是 `b[s:e].decode("utf-8")`),本來就保留 `\r`。
  - `_choice_file_text` 的兩個呼叫端:`_KillCompileCore.restore` 在 30167 與 30174,`_InfectPrep._present` 在 30605。它們都是在跟 `apply_compile` 讀到的 `orig` 比,現在讀法一致。
  - repo 全檔的 `newline=` 只出現在這四處與 47367 的 csv。33887 和 36604 的註解說明,專案避開 `write_text(newline=)` 是因為 Python 3.10 才有,而 `open(..., newline="")` 沒這個限制。
- 需要留意的既有差異:舊的逐支 guard-kill 流程讀寫沒帶 `newline`,讀在 29277,寫在 29301。它的壞法 old 是人寫的配方文字,走另一層,不是這輪新引入的。
- 結論:不列為發現。

**② `_kotlin_str_lit` 沒有更通用的既有跳脫工具**
- 查證:
  - `grep` 找 `str_lit`、`Kotlin.*escape`、`json.dumps.*replace("$"` 都只有它本身。
  - 呼叫端只有 30352 的觀測式和 68364 的 `SCOPE_LIST`,共用同一支。
- 實跑(python3,正規式照 diff 原文):
  - `"a\fb"` 得 `"a\u000cb"`。
  - `"C:\\foo"` 保持 `"C:\\foo"`。
  - `"C:\\\ffoo"` 得 `"C:\\\u000cfoo"`。
  - `"\\\\\f"` 得 `"\\\\\u000c"`。
- 結論:不列為發現。

**③ 新原因字串登記方式**
- `節點跨行` 歸「資格」類,`嫌疑太多` 歸「時間與環境」類,兩者都加進既有的 `_CHOICE_INFECT_WHY` 字典(`scripts/lumos:82545`)。
- 沿用既有登記形式,沒有另開表。
- `時間不夠` 在 `_apply` 新增的兩處 `got is None` 早退,用的是既有的原因字串。
- 結論:不列為發現。

## 修補鏡頭三問
1. 原問題的修復效果:本席只做架構對齊。四處修補的寫法與既有一致,沒有另跑原問題的行為重現,所以這題未判定。
2. 修補處的正常、錯誤與相鄰路徑:本席讀過 `_apply`、`_solo`、`_present`、`restore` 的呼叫關係,沒看到跨層直呼或分叉。沒有實跑 Kotlin 編譯,本機沒有編譯器,屬未驗範圍。
3. 新發現 A1 的同一案例:
   - 輸入:HEAD 沒變的正常路徑。
   - 預期:修前與修後 `_infect_head_moved` 回 False。
   - 查證:只用讀碼確認等價,沒有兩版實跑,所以未判定。

## 其他說明

派工詞附的鎖 `/Users/enzo/.cache/lumos/dispatch-lens/7751f6dc….json.warming` 我沒有刪,也沒動。`ls` 只看到其他三把 `.warming`。派工詞說照派工詞審查即可,我只審了代碼。

我沒有做需要臨時目錄的實驗,所以沒建 `/tmp/lumos-seat-work/code-選擇點存活分得開的輸入/架構對齊-sonnet`。依派工詞本應只跑那一行刪除指令,目錄不存在,我沒有執行。

另外,我把 `d9f43b1f2` 版的 `scripts/lumos` 抽到 `/tmp/lumos_head_d9.txt` 來讀,這份是我自己建的暫存檔,不在 repo 內。

最嚴重 severity:minor;blocking 共 0 條
