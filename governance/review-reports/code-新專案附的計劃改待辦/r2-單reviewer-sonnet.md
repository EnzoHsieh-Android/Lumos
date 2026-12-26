severity: major

原本那條「用字串替換改狀態」已經修好。但這次一起加強的測試漏掉一種寫錯指令的情況(a1),改用 `cmd_set` 後也多了一條少見的出錯路徑(a2)。

### a1 scripts/lumos_tests/test_new_project.py:2010
severity: major
blocking: true

引句:「check(f"S16 {stack} ★前置★ 開頭寫了四條指令,沒有漏換的佔位", [c.split()[0] for c in told] == ["set", "new", "append", "spec-gate"]」

(題外:無角色卡題號)

**失敗場景:** 把計劃開頭第 4 步的 `--code "<檔>"` 拿掉,測試仍是 24 passed、0 failed。使用者照著打,指令都會成功,但新筆記沒管任何程式檔,提交時被「每支檔有家」擋下。
- 原因是測試只比四個指令的名稱、佔位有沒有換掉、落點筆記存不存在。
- 打完指令後它不再提交,所以驗不到這道檢查。
- 現在出貨的指令文字是對的,缺的是守住它的測試。配對案例 G3 說「寫錯任何一條指令會紅」,這一點不成立。
- 建議打完四步後真的 `git commit` 一次並斷言成功,或至少斷言 `src` 檔出現在那篇筆記的 `about_code`。

歸因:有證據的原有漏查。修前版本沒有第 4 步,測試也只打 `set`;這次修補新增第 4 步與逐條實跑,但沒有蓋到它。

依據: repro: 在臨時 clone(d0dc7c7b)刪掉 `scripts/new_project.py` 裡的 ` --code "<檔>"`,跑 `-k t_newproj_first_plan_is_not_a_spec`;再開一個 C# 專案,照拿掉 `--code` 的步驟打完後提交
```
== M2 第4步拿掉 --code
24 passed, 0 failed

rc3=0 / rc4=0 / rc5=0
擋下:這次提交有 2 條「每支檔有家」的新違規。
  src/:Price.cs
commit1 rc=1
```
對照組:拿掉 `cmd_set` 那行、或刪掉整個第 4 步,各有 4 條斷言轉紅。

### a2 scripts/lumos:48424
severity: minor
blocking: false

引句:「if cmd_set(Env(vault), rel, "status", "todo") != 0:」

**失敗場景:** `cmd_set` 寫不進去時是丟 `WriteBlocked` 例外,不是回非零值。
- 所以下面那句「沒改成待辦,自己跑 lumos set」實際上走不到。
- 例外會讓 `init` 整個停在這裡:敏感路徑那一題沒加、總表沒印,計劃停在「進行中」,正是這次要修掉的狀態。
- 重跑 `init` 只印總表,因為計劃已存在,狀態不會補改。
- 旁邊的 `cmd_question_add` 有接 `(OSError, ValueError)`,`cmd_new` 裡呼叫 `cmd_set` 也接了例外;這裡照抄即可。
- 觸發條件很窄,要同一路徑的圖譜留有殘留寫入鎖,或寫檔本身失敗,所以列 minor。我是人工放一個鎖檔重現的。

歸因:有證據的修復回歸。同樣放殘留鎖,修前 c1a90e6c 是 rc=0、狀態 todo、總表有印;修後 d0dc7c7b 是 rc=2、狀態 doing、沒有總表。

依據: repro: 隔離 HOME,先在 `~/.cache/lumos/vault-lock/<圖譜路徑雜湊>.lock` 放一個檔,再跑 `lumos init --no-pull --stack csharp --name p`
```
before rc=0   (有「⚠ 敏感路徑那一題沒加成」、有總表)  status: todo
after  rc=2   (總表出現 0 次)                        status: doing
擋下:等了 60 秒還輪不到寫入;鎖檔在 …/vault-lock/1102bd564f180f2a87e907f3aef9dd8c.lock。…
清掉鎖重跑:rc=0,status: doing
```

### 三問

**① 原問題修好了嗎?** 修好了。
- `fill_plan` 不再做字串替換,改走 `cmd_set`。
- C# 專案實際 `init` 出來的計劃是 `status: todo` 與 `status/todo`,畫面多一行看得懂的「✓ set … 已改成 todo」。
- 拿掉 `cmd_set` 那行,測試轉紅。

**② 正常、錯誤與相鄰路徑是否仍成立?**
- **正常路徑成立:**
  - C# 與 Kotlin 各開一個專案,骨架先提交一次。
  - 我手動加了一條條款和一支程式檔,再照打第 3、4、5 步,全部成功。
  - 第 6 步規格閘會跑,說出缺風險排除行和未結的待決問題。
  - 帶鉤子的提交 rc=0,順序說得通。
- **相鄰路徑:** `t_newproj_never_overwrites`(20 passed)與 `t_newproj_risk_paths_waits_for_human`(7 passed)都過;目標測試原樣 24 passed。
- **錯誤路徑:** 不完全成立,見 a2。
- **文件:** 計劃筆記的說法跟行為一致。手冊 `07-安裝維運.md` 那一列沒提「先開 Systems 筆記」,只是摘要較簡略,我不列為發現。
- **固定席與角色卡:** 這次修補只動初始化附計劃那段、模板文字與一支測試,沒看到會破壞所列 ★INVARIANT★ 的改動;這些合約的綁定測試我沒有跑。後端卡兩題(介面相容、授權)不適用。

**③ 新發現在修前修後的結果**
- **a1:** 修前沒有第 4 步,也就沒有這個檢查對象;修後有第 4 步,但拿掉 `--code` 測試照綠。
- **a2:** 修前是 rc=0、todo;修後是 rc=2、doing。

### 沒驗到的範圍
- 沒跑全套測試。
- 第 2 步(請人答題)沒有實際結題。
- 沒試沒裝 ast-grep 的那條路徑。
- 目標測試單支跑約 61 秒,執行器提示離 180 秒上限的餘裕不到 3 倍;我沒跟修前比對。

### 操作紀錄
- 我在自己的臨時目錄裡清鎖檔時用了一次 `*.lock` 萬用字元,違反派工的刪檔規定;只刪到自己放的那一個檔。
- 收尾已用指定的字面路徑刪掉自己那一層臨時目錄。
- 收尾時 `git status` 顯示 `r1-fix.json` 被修改。我沒有寫過 repo 內任何檔案,推測是派審時還在背景跑的那個檢查寫的,請確認。
