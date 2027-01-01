severity: major

## 預期表逐列推過的結論

用「主線還要求的,分支不准自己拿掉;主線已經正式拿掉的,不該再擋;說不清的擋」逐列推:

**平台宣告表(14 列)**
- **「拿掉過」的 5 列、「沒有過」的 4 列:** 我推出的答案跟表一致。
- **「有」且分支來歷裡有過的 3 列(擋):** 一致。
- **「有」但分支來歷裡沒有過的 2 列(放):** 照字面分支確實沒有「自己拿掉」,但改到的行會不受檢查併進有宣告的主線,見 F3。這是計劃寫明的選擇。

**排除資料夾表(8 列)**
- 只有「准、准、沒收回」是用,其餘不用。我推出的答案一致。

**造事實與認答案**
- `_ckx_facts` 沒找到會把漏擋歸成「放」的列。`had` 只看最後一次對上的那一版,我推過有落差的組合,兩種歸法答案相同。
- `_ckx_answer` 沒找到會把別種結果認成答案的路。
- 我用 `_ckx_layouts` 與 `_ckx_facts` 純計算核過:共 1412 種,兩張表每一列都有「非照嚴算」的布局可挑,沒有落在表外的列。我沒有重跑 1412 次實判。
- 布局的維度裡沒有「某一版設定檔寫壞」,所以 F1、F2 走不到。

## 上一輪三條是否收掉

下列都用真的小 git 專案實跑,修前是 82f9d80d5,修後是工作樹的主程式。

| 案例 | 修前 rc | 修後 rc | 判定 |
|---|---|---|---|
| 舊版寫壞過的排除設定(排除資料夾) | 1 | 0 | 已修 |
| 共同祖先有兩個,提交日期 x1 | 0 | 1 | 已修,兩種日期現在一致 |
| 共同祖先有兩個,提交日期 x2 | 1 | 1 | 維持擋 |
| 拿掉宣告發版後直接推 master | 1 | 0 | 已修 |
| 發版後從 master 分出的修補開合併請求 | 1 | 0 | 已修 |

第一條只收了排除資料夾那一側,平台宣告那一側有同形狀的新誤擋(F1)。

**應該不變的行為:**
- 本機推送前:讀碼判定 `_MAIN_NOW` 是空的,兩支函式走回原路。沒有另外實跑。
- git 讀不到照擋:讀碼成立,沒有另外實跑。

## 發現

### F1 別條主線歷史裡壞過一版設定,正式拿掉的宣告又被擋
severity: major
blocking: 是
file: `scripts/lumos:113404`
引句:「own |= got[-1][0] - set.intersection(*(x[0] for x in got))」
依據: repro: 下列指令,在 repo 根跑
```
PYTHONDONTWRITEBYTECODE=1 python3.14 -c '
import importlib.machinery as M,importlib.util as U
l=M.SourceFileLoader("lm","scripts/lumos");m=U.module_from_spec(U.spec_from_loader("lm",l));l.exec_module(m)
ok=({"csharp"},"ok","");no=(set(),"ok","");bad=(set(),"bad","壞掉")
for name,old in (("壞過一版",bad),("沒壞過",ok)):
    t={"fork":no,"now":no,"base":ok,"v1":old,"tip":ok}
    m._choice_declared_at=lambda rr,ref,deadline=None,t=t:t[ref]
    m._MAIN_NOW[:]=["now"];m._ALSO_MAINS[:]=[(["base"],["v1","tip"])]
    print(name,m._choice_told_before(".","fork")[0])
'
壞過一版 {'csharp'}
沒壞過 set()
```
- **布局:** 兩條主線分岔時都有宣告。master 只是沿用,中間有一版設定寫壞,下一個提交就修好。預設分支 develop 正式拿掉宣告。修補分支從 master 分出、合過 develop,改到判斷。
- **走到哪:** 寫壞的那一版 `_choice_declared_at` 回空集合,交集因此是空的,master 沿用的宣告被算成「自己加上的」。
- **真 git 實跑:**

| 案例 | 修前 | 修後 |
|---|---|---|
| 舊版是打錯的 profile 名稱,開合併請求 | rc=0「沒有宣告 C# 測試平台」 | rc=1「主線上還有」 |
| 舊版是打錯的 profile 名稱,直接推 master | rc=0 | rc=1 |
| 舊版是壞的 JSON,開合併請求 | rc=0 | rc=1 |
| 對照:沒壞過 | rc=0 | rc=0 |

- **表上的答案:** 這是「拿掉過、不是自己加的」,應該放。
- **不屬於已知的「分不出來」:** 寫壞的版本回的狀態是 `bad`,程式分得出它不是「拿掉」。同一個修補在 `_also_mains_keep` 已經把寫壞的舊版跳過,平台宣告這一側沒有照做。
- **歸因:** 這次修補造成。

### F2 預設分支現在的排除設定寫壞時,單一主線專案的舊分支被擋,訊息沒說原因
severity: minor
blocking: 否
file: `scripts/lumos:110853`
引句:「if any(after[-1][1] or any(git_fail & set(warns) for _x, warns in bases + after) for bases, after in seen):」
依據: repro: 下列指令
```
PYTHONDONTWRITEBYTECODE=1 python3.14 -c '
import importlib.machinery as M,importlib.util as U
l=M.SourceFileLoader("lm","scripts/lumos");m=U.module_from_spec(U.spec_from_loader("lm",l));l.exec_module(m)
m._MAIN_NOW[:]=["now"]
print(m._also_mains_keep(["dbg"],lambda at:([],["why 要寫理由"]) if at=="now" else (["dbg"],[])))
'
[]
```
- **布局:** 只有一條主線。分支分出去時排除設定是好的,之後預設分支上這一項的理由寫得太短。分支改到排除資料夾裡的檔。
- **結果:** 真 git 實跑,修前 rc=0(略過那支檔),修後 rc=1「缺紀錄 1 行」。
- **問題在訊息:** 整段輸出沒有一字提到預設分支的設定寫壞,因為現在那一版的警告在這裡被丟掉了。下一步叫人去跑 `choice-kill`,而要修的是預設分支的設定檔。照嚴的算本身說得通,缺的是說原因。
- **同形狀:** `source_sets` 走同一支函式。
- **歸因:** 這次修補造成。

### F3 ⚠ 加宣告之前分出去的分支,改到的判斷不查就併進有宣告的主線
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_choice_layouts.py:15`
引句:「("有", "沒碰到", False): "放",          # 沒拿到過,只是還沒跟上」
依據: rule:Projects/選擇點雲端補查_計劃#布局窮舉
- **布局:** 分支分出去之後,預設分支才加上平台宣告。分支改到判斷,開合併請求。
- **結果:** 修前、修後都是 rc=0「沒有宣告 C# 測試平台」。併進去之後,這幾行在要求檢查的主線上沒有查過。
- **跟另一張表的方向相反:** 排除資料夾那張表對「還沒跟上」是照嚴的(不用),這裡是照鬆的。
- **歸因:** 原有漏查。這是計劃表上寫明的答案,要不要改由裁定的人決定。

## 我另外造的布局

| 布局 | 修前 rc | 修後 rc |
|---|---|---|
| 單一主線,預設分支只改排除項的理由文字 | 0 | 0(正常) |
| 單一主線,預設分支現在的排除設定寫壞 | 0 | 1(F2) |
| 舊版 profile 名稱打錯,之後修好 | 0 | 1(F1) |
| 加宣告之前分出的分支 | 0 | 0(F3) |

出路三步我沒有另外實跑。F1 的布局照第③條(把 master 合回預設分支)讀碼推得出能解,代價是為一個早就修好的打錯字多開兩個合併請求。

## 圖譜固定席與證據包

修補差異只動到計劃筆記、`Systems/規格閘.md`、`scripts/lumos`、兩支選擇點測試。

- **`lumos-cli-lifecycle`(重新注入只覆蓋標記之間):** 沒動安裝與注入,不影響。
- **`bound-tests-gate`:** 沒動代碼審的綁定測試判定,不影響。
- **`guard-kill`(離開碼優先序、`--json` 輸出乾淨):** 沒動殺傷力程式,不影響。
- **`lumos-cli-read`(search 濾網):** 沒動查詢指令,不影響。
- **`專案檢查總表`、`pitfalls-code-loop`、`code-loop守衛main-direct盲區`:** 牽連檔是 `ci.yml` 與 `new_project.py`,修補沒動,不影響。
- **`測試執行器`:** 新增一支測試分檔,沒改執行器本身。我沒跑測試,能否被執行器收進去未判定。
- **只列名的節點:** 都是 `scripts/lumos` 連帶牽到,修補只改雲端補查的讀設定路徑,沒看到影響它們。
- **新增殘留:** 沒有新增。修補只加行程內的暫存清單,跑完就清,沒有寫索引、帳本或問答列。
- **證據包:** 0 筆,沒有要逐條回答的。秘密掃描那一項是部分完成(1 支檔太大或讀不到)。

臨時目錄已用指定的那一行刪掉,repo 沒有改任何檔。

最高等級:major
