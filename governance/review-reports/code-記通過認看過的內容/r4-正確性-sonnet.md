severity: major

## F1
severity: major
blocking: 是
引句:「印 files 的差異,一律照清單點名、不用排除的寫法:git 的排除連同名資料夾底下的檔一起扣,跟判定說的會不一樣。」
依據: repro: 在複本裡建臨時 repo。main 上有文字檔 `lib`;分支把它換成資料夾 `lib/`,裡面放 3 MiB 隨機的 `big.bin` 和 `x.py`;然後跑 `lumos code-loop freeze --out …`。
```
[修後 bae61490d]
材料寫好了(12265 行) … 這些檔席只看得到「有變」(圖檔這類,或太大):lib/big.bin
bytes 7247767
[diff --git a/lib b/lib, diff --git a/lib/big.bin b/lib/big.bin, diff --git a/lib/x.py b/lib/x.py,
 diff --git a/lib/big.bin b/lib/big.bin, Binary files /dev/null and b/lib/big.bin differ]
[修前 47b26517e]
材料寫好了(19 行) …
bytes 690
[diff --git a/lib b/lib, diff --git a/lib/x.py b/lib/x.py, diff --git a/lib/big.bin b/lib/big.bin,
 Binary files /dev/null and b/lib/big.bin differ]
```

**位置**:`scripts/review_cover.py` 的 `Tree._print`。

**原因**:`:(top,literal)lib` 只關掉萬用字元,照樣比中 `lib/` 底下的所有檔。`lib` 這個「舊版是檔、新版是資料夾」的路徑落在 `shown` 清單,那一次呼叫帶 `--text`,結果把判成看不懂的 `lib/big.bin` 整份倒進材料。後面 `some` 那一段又把它印了一次「有變」。

**後果**:
- 違反 S7「大的二進位不倒進材料」和「每支檔只出現一次」。
- 指令同時告訴人「這支只看得到有變」,材料裡卻有它的全文。
- 3 MiB 就讓材料變成 7 MB、一萬兩千行,切包派席等於審亂碼;大影片或資料檔會更大。

**同一機制的其他情況(未逐一重現)**:子模組換成直接收進來的資料夾、捷徑 `assets` 換成真的圖檔資料夾,都是常見改法。撞到的檔、卷證資料夾裡的檔,也可能因為同樣的比中方式被重印。

**不影響的部分**:重新產生的結果是固定的,我沒看到它讓判定誤放行。

**建議**:有清單中的檔落在另一支點名路徑底下時,那一次呼叫要把它精確排掉,或把輸出按檔頭篩過。補一支「檔變資料夾、裡面有大二進位」的測試。

**歸因:有證據的修復回歸。** 同一支腳本、同一個案例,修前 690 位元組、修後 7247767 位元組。修前只有要排除超過 500 支的退路、以及卷證資料夾那一段才逐檔點名;這次改成一律點名。

## F2
severity: minor
blocking: 否
引句:「renames = renames and sum(len(self.host.raw_path(f)) + 20 for f in shown) <= NAMES_MAX」
依據: repro: 在複本裡刪掉這一行、同步更新 `_REVIEW_COVER_DIGEST`,再逐支跑三支測試。
```
t_cover_freeze_prints_every_judged_file  7 passed, 0 failed
t_cover_freeze_mixed_sides               12 passed, 0 failed
t_cover_freeze_shows_big_code            8 passed, 0 failed
```

**失敗情境**:「檔名合計超過 60 萬位元組就 500 支一批、不認改名」這條分支沒有任何測試走到。它是防命令列過長的守衛,整道拿掉測試照綠;拿掉後,超大搬家的凍結會卡在系統的參數長度上限。

測試裡「一批 2 支」的案例改的是 `PATHS`。認改名時主段用的批次大小是 `len(names)`,所以它沒有走到分批路徑。

**建議**:測試把 `NAMES_MAX` 調小,斷言那時印成刪除加新增、而且每支檔都在。

**歸因**:這次新增的程式沒有測試,屬覆蓋缺口,不是行為回歸。

## 三個問題的回答

**① 上一輪的問題修好了嗎**

我不讀 r3 席報告,所以照 `r3-fix.json` 的四組案例查。做法是把 `scripts/lumos` 與 `review_cover.py` 換回 47b26517e,跑修後的測試,再換回來。

| 組 | 修前 | 修後 | 判定 |
|---|---|---|---|
| G1 紀錄同名資料夾裡的程式不見 | `t_cover_freeze_prints_every_judged_file` 2 條紅 | 7 綠 | 這個案例已修好,但修法帶出 F1 |
| G2 新舊只有一邊看得懂 | `t_cover_freeze_mixed_sides` 7 條紅;`t_cover_freeze_shows_big_code` 1 條紅 | 12 綠、8 綠 | 列舉的案例已修好;檔變資料夾的情況不成立(F1) |
| G3 在主線上工作、印出的指令照抄走不通 | `t_cover_recheck_names_files` 1 條紅 | 10 綠 | 已修好(只驗了這一個情境) |
| G4 筆記裡的測試名 | 只改筆記 | 未跑 | 未判定 |

**② 有沒有弄壞別的行為、夾帶無關改動**
- 弄壞的是 F1。
- 在我讀過的差異裡,沒看到與這批修正無關的程式改動。
- `review_cover.py` 與新測試檔的 sha256 跟錨定檔一致。

**③ 跟旁邊同類的檔做法是否一致**:這次沒有新增程式檔。

## 證據包與表態

- **誤報: E7e13cb93ef52 理由:** `scripts/lumos` 那一行的 `open` 在 `with` 裡,會釋放。
- **Efd5da2dd1c6e、Ec13ee3166176(async、平行)**:不適用,都是同步、逐次呼叫 git。
- **E876b46d7022a(外呼)**:git 呼叫有單次上限與總截止時間,成立。
- **Eec3e726527a6(記憶體)**:讀內容有分批上限,但 `_print` 把整份差異收在記憶體裡,F1 的情況會連大二進位一起收,「satisfied」這個表態要打折。
- **Ef346573f6e5f(熱路徑)**:沒看到問題。

## 圖譜固定席

- **design-loop(處置閘合約)**:這次沒動閘的判法,不影響。F1 只會讓材料變大。
- **lumos-cli-read(search 排除 superseded)**:沒碰搜尋,不影響。
- **測試假綠形態**:新測試有前置斷言;F2 是一處沒走到的分支。
- **loop-convergence-recording、pitfalls-code-loop 與其餘列名節點**:改動限於材料怎麼印、整份重凍的起點、主程式移掉一個沒人用的欄位,沒看到破壞它們的行為。只列名的節點我沒有逐篇打開。
- **尾端殘留段**:派工內容沒有附。

## 角色卡
- **be-api-compat**:`host.records` 欄位移除,兩支檔靠內容指紋綁在一起更新。同樣輸入下,修前與修後印出的材料可能不同;功能 12-29 才生效,沒列為發現。
- **be-authz**:沒有端點,不適用。

## 未驗範圍
沒跑整套測試。Windows 命令列長度、sha256 物件格式的 repo、多個分岔點配上算不出分岔點的起點,都沒實測。我自己那一層臨時目錄已刪除。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/review_cover.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/lumos_tests/test_review_cover.py`
