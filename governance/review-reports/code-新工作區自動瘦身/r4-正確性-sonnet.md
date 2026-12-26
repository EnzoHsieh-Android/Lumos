severity: minor

## F1 掛鉤路徑設在個別工作區設定時,照訊息的指令做沒有效果

severity: minor

blocking: 否

引句:「把掛鉤路徑設成主目錄那份的絕對路徑,另開的工作區就收得了;主目錄自己收不了,留著完整的:」

依據: repro: `bash exp.sh` 的 A 段(另開工作區用 `git config --worktree core.hooksPath scripts/hooks`,再照訊息做)
```
-- after following
擋下:沒有瘦身:git 掛鉤用的是這個工作區自己的檔(…/Aw/scripts/hooks),…
local	…/A/scripts/hooks
worktree	scripts/hooks
(從 Aw 再開 Aw2)
這個新工作區沒有瘦身(原因在上面),審查證據都在,照常可用。
a <- on disk Aw2
(從主目錄開 Aw3)
<- on disk Aw3      ← 瘦的
```
- **問題**:個別工作區的值蓋過訊息教寫的共用值,所以照做後同一個工作區仍被同一句話擋下。
- **連帶影響**:從這個工作區再開的新工作區會複製 `config.worktree`,也收不了。只有從主目錄開的才是瘦的。
- **範圍**:要有人自己用 `--worktree` 設掛鉤路徑才會發生,少見;證據不會少。新增的 PITFALL 說「四種情況都成立」,也沒涵蓋這第五種。
- **建議**:訊息補一句「若這個工作區另外用 `--worktree` 設過,先 `git config --worktree --unset core.hooksPath`」。
- **歸因**:有證據的原有漏查。修前 ffd02e90f 的 F 段印「改成主目錄那份的絕對路徑再試」,照做後仍被擋;修後 249b5842 的 A 段結果相同。

## F2 指令的路徑沒有引號,主目錄路徑含空白時照抄會讓所有掛鉤安靜失效

severity: minor

blocking: 否

引句:「git config core.hooksPath <主目錄>/scripts/hooks」

依據: repro: `git -C "…/D sp" config core.hooksPath …/D sp/scripts/hooks`(照字面代入、不加引號)
```
rc=0
scripts/hooks
…/正確性-sonnet/D
(git rev-parse --git-path hooks)
…/正確性-sonnet/D
```
- **問題**:git 把空白後半段當成 value-pattern,離開碼 0,另外加了一筆截斷的值。之後生效的是那一筆,提交前與推送前的掛鉤都不再執行。
- **測試沒測到**:新測試代入時自己加了 `shlex.quote`,比使用者照抄多做了一步。
- **建議**:訊息寫成 `git config core.hooksPath "<主目錄>/scripts/hooks"`,或直接印出用 `shlex.quote` 處理過的實際主目錄路徑。
- **歸因**:有證據的原有漏查。修前訊息是同一個不帶引號的佔位寫法(`git show ffd02e90f:scripts/evidence_sparse.py` 第 372 行)。含空白的實跑只做在指令本身,與程式版本無關。

## 三問

**① 原問題修好了沒,有什麼行為證據**
- **c1(掛鉤在自己樹裡的說明)**:常見情況修好了。
  - 另開工作區用相對路徑:照指令做完,同一個工作區就收得了(E 段)。
  - 主目錄用相對路徑:照做後新開的是瘦的,主目錄自己仍收不了,跟訊息講的一致(B 段)。
  - 全域設定指進自己的樹:照做後收得了,因為共用設定蓋過全域(C 段)。
  - 例外是上面的 F1、F2。
- **c2(捷徑指到工作區子資料夾)**:有證據。拿掉 `realpath` 那一步,`t_evslim_clone` 紅 1 條,正是該捷徑案例。

**② 正常、錯誤與相鄰路徑是否仍成立**
- **指定的五支子集**:修後全綠(17、29、17、14、9),修前版本的同名五支也全綠(13、26、15、13、9)。
- **`_our_hook` 合併**:
  - LF、CRLF、記號只在行中、檔案不存在、給的是資料夾,結果與修前一致。
  - 唯一差別在開複本那處讀到非 UTF-8 內容:修前丟 `UnicodeDecodeError`;修後依記號行判斷,有完整記號行就回 True,沒有回 False。
  - `r4-repair-binding.json` 寫「修後當不是我們的」,對有記號行的情況不準確。開複本用的是工具自帶的掛鉤,實務上碰不到。
- **新測試確實走到要測的地方**:在複本裡改壞下列五處(指紋同步改),全部會紅:
  - 開複本的 `realpath`
  - 記號改成子字串比對
  - 掛鉤資料夾的 `realpath`
  - 訊息裡的指令
  - 目的地的 `abspath`
- **會不會因機器不同而錯紅**:讀程式沒看到依賴特定暫存路徑、git 訊息或地區設定的斷言。只在 macOS 跑過,Linux 與 Windows 未驗。
- **筆記新增的 PITFALL**:照著做不會做錯;「四種情況都成立」的涵蓋缺口見 F1。

**③ 新發現在兩版各是什麼結果**
- F1:修前修後都擋,指令都無效。
- F2:兩版訊息都不帶引號。
- 沒有發現由這次修補引入的回歸。

**其他檢查**
- **固定席筆記**:派工附註寫這次沒有附固定席節點,沒有可逐條判的項目。
- **角色鏡頭**:`be-api-compat` 看過,沒有對外欄位或指令參數改動;`be-authz` 不適用,沒有端點。
- **證據包 E876b46d7022a**:只是棧別提問,這次修補沒有新增對外呼叫。
- **清理**:我在自己那一層做的實驗與複本已刪除;repo 沒有改動,`git status` 裡那支未追蹤的帳本檔是開始前就有的。

總結:最高等級 minor,blocking 0 條。
