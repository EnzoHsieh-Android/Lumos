severity: major

# 第 2 輪 資源席(資源-sonnet)報告

最直接的結論:15 秒時間上限罩不住。我找到三個「修補本身造成」的新問題,都是平方級。修前的版本在同一個輸入上都是線性。三個都需要病態輸入,一般的計劃與測試檔碰不到,所以我標 `blocking: no`。

另有四個原本就有的小洞(F4 到 F7)。子程序與檔案把手沒有發現殘留,細節在〈三問〉。

### F1 數字切詞的「千分位逗號鏈」寫法在長逗號數列上是平方級
severity: major
blocking: no
引句:「(?:[0-9]{1,3}(?:,[0-9]{3})+(?!,?[0-9])|[0-9][0-9_]*)」
依據: repro: `PYTHONPATH=<含 ld.py 的目錄> python3.14 -c "from ld import *; M=load('scripts/lumos'); print([(n*4, tm(M._so_tokens,'1'+',000'*n+'0')) for n in (5000,10000,20000)])"`(`ld.py` 是我在實驗目錄寫的 12 行載入小工具,用 `SourceFileLoader` 載入 `scripts/lumos`,`tm` 是計時函式)
```
修前 old_lumos : [(20000, 0.01), (40000, 0.01), (80000, 0.03)]
修後 scripts/lumos: [(20000, 0.84), (40000, 3.27), (80000, 16.69)]
```
- 輸入:一行 `1,000,000,…,0`(逗號加三位數接成一長串,最後接不上的那一格)。用在需求原話、條款、預期值表、測試字串、舊檔的任何一處。
- 走到哪:`_so_tokens` 的 `num` 分支。鏈尾的負向前瞻失敗後,引擎一格一格退回。`,` 之後的每個位置又都能當新起點,各自再掃到鏈尾。
- 完整指令(`spec-origin` 與 `spec-gate`):這段在 `_so_quotes`、`_so_human_source` 裡,沒有截止時間檢查。把這行放進 `## 需求原話`,實測如下:
```
n=10000(40KB):spec-origin 9.4s;spec-gate --no-run 9.7s
n=20000(80KB):spec-origin 32.6s;spec-gate --no-run 29.7s(修前同輸入 1.7s / 1.9s)
```
- 同一個切詞也用在測試檔的字串常值。每行上限 2 萬字,不夠擋,因為上限是逐行,而這個成本是逐行累加。
歸因:有證據的修復回歸(逗號分組寫法是 r1 修補新加的,修前版本同輸入 0.03 秒)

### F2 「1萬筆」的單位連乘在長「萬」串上是平方級,超過 1075 個還會崩成 Traceback
severity: major
blocking: no
引句:「v = str(int(v) * math.prod(_SO_ZH_UNIT[c] for c in unit.group()))」
依據: repro: `PYTHONPATH=<含 ld.py 的目錄> python3.14 -c "from ld import *; M=load('scripts/lumos'); print([(n, tm(lambda: M._so_tokens('9'*20+'萬'*n+'筆'))) for n in (20000,40000,80000)])"`(`tm` 的函式內沒接例外,所以下面列的是 `tokens` 層的耗時;`ValueError` 是我另外單跑 `'9'*20+'萬'*1100+'筆'` 得到的)
```
修前 old_lumos : 0.00 / 0.00 / 0.00 秒,不丟例外
修後 scripts/lumos: 0.22 / 0.74 / 2.76 秒;1100 個「萬」→ ValueError: Exceeds the limit (4300 digits)
```
- 輸入:原話裡 `數字` 加很多個 `萬`(或 `十百千億`)再加 `筆`。
- 走到哪:`_SO_ZH_TAIL_RE` 用佔有式吃下整串單位。`v` 長度有限制(≤20),但單位串長度沒有。`math.prod` 乘出巨大整數,連乘本身是平方級。整數超過 4300 位後,`str()` 丟 `ValueError`。
- 完整指令:`_so_quotes` 沒有 try。250KB 的原話實測:
```
修後:spec-origin 30.5s,rc=1,traceback(ValueError);spec-gate --no-run 29.5s,印「算不出來(ValueError…)」
修前:spec-origin 1.8s,rc=0
```
- `spec-gate` 與 `spec-trace` 會接住例外,只是白等 30 秒。`spec-origin` 本身沒接,直接崩。
歸因:有證據的修復回歸(`_SO_ZH_TAIL_RE` 與 `math.prod` 是 r1 修補新加的)

### F3 巢狀的 `check(`、`require(` 這類「像斷言但不認得」的呼叫是平方級
severity: major
blocking: no
引句:「if _so_expr_values(rb[m.end():k], cs):」
依據: repro: `PYTHONPATH=<含 ld.py 的目錄> python3.14 -c "from ld import *; M=load('scripts/lumos'); w=lambda s:'\n'.join(s[i:i+15000] for i in range(0,len(s),15000)); cs=lambda b:'using Xunit;\npublic class A {\n  [Fact] public void T() {\n'+b+'\n  }\n}\n'; print([(n,tm(M._so_file_tests,cs(w('Check('*n+'x'+')'*n+';')),True,time.monotonic()+999)) for n in (1000,2000,4000)])"`(`time` 由 `ld.py` 帶入;`tm(f,*a)` 會把引數逐個轉給 `f`)
```
修前 old_lumos : 0.01 / 0.01 / 0.02 秒(修前沒有 _so_odd)
修後 scripts/lumos: 0.90 / 3.83 / 16.23 秒
Kotlin 的 require( 同形:1.0 / 3.83 / 15.21 秒
```
- 輸入:27KB 的 C# 測試檔,函式裡 `Check(` 巢狀 4000 層,最內層是 `x`。
- 走到哪:`_so_odd` 在值為空時只把 `pos` 推到 `m.end()`,於是每一層都對自己整段剩餘文字重跑一次 `_so_expr_values`。
- 完整指令:`_so_file_tests` 只在「函式與函式之間」查截止時間,單一函式內不查。實測 4000 層:
```
spec-origin 19.0s;spec-gate --no-run 17.4s
修前同檔:2.3s / 2.5s;沒有巢狀的對照:2.2s / 3.0s
```
- 8000 層約 54 秒。
歸因:有證據的修復回歸(`_so_odd` 是 r1 修補新加的)

### F4 C# 的 `Assert.Null(`、`NotNull(`、`Empty(`、`All(`、`Multiple(` 等「不含預期值」的斷言巢狀時是平方級
severity: minor
blocking: no
引句:「args = _rg_split_args(rb[a + 1:b], angle=False, stripped=sb[a + 1:b])」
依據: repro: `PYTHONPATH=<含 ld.py 的目錄> python3.14 -c "from ld import *; M=load('scripts/lumos'); w=lambda s:'\n'.join(s[i:i+15000] for i in range(0,len(s),15000)); cs=lambda b:'using Xunit;\npublic class A {\n  [Fact] public void T() {\n'+b+'\n  }\n}\n'; print([(n,tm(M._so_file_tests,cs(w('Assert.Null('*n+'x'+')'*n+';')),True,time.monotonic()+999)) for n in (1000,2000,4000)])"`
```
修前 old_lumos : 0.35 / 1.60 / 4.78 秒
修後 scripts/lumos: 0.49 / 1.77 / 5.17 秒(8000 層 25.9 秒;修前 19.1 秒)
```
- 走到哪:引數先 `_rg_split_args` 切完,才判斷是不是「不含預期值」而 `continue`。`continue` 後 `pos` 只進到 `m.end()`,每層都重切整段剩餘文字,而且這條路不計入 2000 條上限。
- 修法方向:先判名字再切引數。
歸因:有證據的原有漏查(修前同輸入已經是平方級)

### F5 `_so_decls` 在沒有分號的 Kotlin 檔上對每個宣告掃到檔尾
severity: minor
blocking: no
引句:「ends = [x for x in (stripped.find("\n", m.end()), stripped.find(";", m.end())) if x >= 0]」
依據: repro: `PYTHONPATH=<含 ld.py 的目錄> python3.14 -c "from ld import *; M=load('scripts/lumos'); d=lambda n:'import org.junit.Test\n'+''.join('val v%d = %d\n'%(i,i) for i in range(n))+'class A {\n  @Test fun t() { assertEquals(1, f()) }\n}\n'; print([(n,tm(M._so_file_tests,d(n),False,time.monotonic()+999)) for n in (50000,100000,200000)])"`
```
修前 old_lumos : 1.20 / 4.43 / 13.82 秒
修後 scripts/lumos: 1.08 / 3.81 / 16.98 秒
```
- 走到哪:Kotlin 沒有 `;`,`find(";")` 每次都掃到結尾回 -1,所以成本是宣告數乘檔案大小。cProfile 顯示 `str.find` 佔 11.5 秒(總共 16.3 秒)。
- 規模:4MB、20 萬個頂層 `val`,不是一般測試檔。
- 修法方向:`find(";", m.end(), 該行行尾)` 限在同一行內。
歸因:有證據的原有漏查(修前同輸入已是平方級)

### F6 預期值展開在「很多斷言、每個都引用很多大常數」時仍然很慢,沒有隨時間截止停下
severity: minor
blocking: no
引句:「cut |= len(vals) > _SO_MAX_VALS」
依據: repro: 一支 Kotlin 測試函式,檔頭 300 個 `val Kj = "<300 個不同的詞>"`,函式內 2000 條 `assertEquals(K0+K1+…+K299, f())`,檔案共 3.5MB;以 `_so_file_tests(text, False, time.monotonic()+999)` 載入執行。
```
修後 scripts/lumos: M=100,S=500(421KB)1.19s;M=200,S=1000(1.4MB)4.40s;M=300,S=2000(3.5MB)14.91s
修前 old_lumos    : M=100,S=500 26.4s;M=200,S=1000 182.7s(我中途停掉,沒跑完 M=300)
```
- 走到哪:上限 `_SO_MAX_VALS` 是在 `vals += got[0]` 全部串完之後才截。每條斷言仍然搬 M×301 個值,並做 `dict.fromkeys`。
- 修補已經讓它快了一個量級以上(原問題算修好),但剩下的成本不受 15 秒上限管。
- 修法方向:串到超過上限就停,不要全部串完才截。
歸因:有證據的原有漏查(修補已部分改善,殘餘仍在)

### F7 取起點的 git 呼叫不吃截止時間
severity: minor
blocking: no
引句:「base = base_arg or _lens_default_base(rr)」
依據: repro: 在 PATH 前面放一支自製的 `git` 轉接腳本(遇到 `merge-base`、`symbolic-ref`、`rev-parse`、`remote`、`config` 就先 `sleep 3` 再轉給真的 git),跑 `GIT_SLOW=3 python3.14 scripts/lumos --vault <vault> spec-origin P_計劃`
```
快速 git:2.8s
每次慢 3 秒:26.4s,rc=0(日誌記到 8 次 git:symbolic-ref、rev-parse 四次、remote、config、merge-base)
```
- `_lens_default_base` 接受 `deadline=`,但 `_so_report` 與 `_so_claims_report` 沒傳,所以每次用預設的 20 秒逾時,總長不計入那 15 秒。
- 修後,`_so_changed` 之後的 `_lens_git_dl` 才被截止時間砍掉,所以印出「git 讀不到…測試寫死的值這次沒查」。
- 這個例子靠自製慢 git,正常機器上這 8 次加起來約 0.4 秒。
歸因:有證據的原有漏查(修前版 26.9 秒,一樣)

## 三問
①原本的問題真的修好了嗎:資源席第 1 輪點名的幾個情境修好了。
- 跑了 `python3.14 scripts/test_lumos.py -k spec_origin_time_budget`,15 項全綠。
- 長空白標頭、很多列舉證引同一段、很多列引同一支舊檔、共用長常數,這幾個我另外也看過成長率是線性。
- 代價是修補新引進了 F1、F2、F3,且只在這三個新寫法上發作。

②修補處的正常、錯誤與相鄰呼叫路徑還成立嗎:
- 相鄰路徑受影響。切詞(F1、F2)走到所有文字入口,新的 `_so_odd`(F3)在每一支測試函式上都跑。
- 一般大小的計劃我也量了:`spec-gate` 多出的部分約 0.65 秒(16 條款的真計劃,`_so_report` 本身計時),`spec-trace` 與 `spec-origin` 沒有可測的差別。
- `spec-gate` 的推送檢查路徑沒有呼叫新函式,不受影響。

③新發現的同一個案例在修前與修後各是什麼結果:F1、F2、F3 的修前與修後數字已逐條附在各發現裡。F4、F5、F6、F7 修前修後都慢,不是修補造成的。

其餘鏡頭回答:
- 子程序與檔案把手:沒有發現殘留。git 呼叫都經 `subprocess.run(timeout=)`,逾時與 Ctrl-C 會殺子程序。`_so_read_worktree` 用 `with open`,寫回有 `_vault_write_lock` 的 context。
- 記憶體:5MB 的數字密集 Kotlin 測試檔單檔尖峰約 240MB(約 60 倍),留存約 20 到 30MB。多檔累計靠 15 秒截止收住,實務上最多三四支大檔,我沒有找到能撐爆的輸入。舊版 blob 一次讀進最多 200MB 再逐一處理,我判為可接受。
- 回溯危險的正則逐一餵最壞輸入(五萬與十萬字比較,見下表):除了 F1 的 `_SO_TOK_RE`,其餘全是線性。

| 正則 | 最壞輸入 | 5 萬字 | 10 萬字 |
|---|---|---|---|
| `_SO_QHEAD_RE` | 夾長空白;答值串 | 0.000 秒 | 0.001 秒 |
| `_SO_QUOTED_RE` | 未收尾的「 | 0.002 秒 | 0.005 秒 |
| `_so_basis_parse`(`_SO_BASIS_END_RE`) | 多個」 | 0.000 秒 | 0.000 秒 |
| `_SO_CS_CALL_RE` | 泛型串;長空白 | 0.007 秒 | 0.022 秒 |
| `_SO_ODD_RE` | 泛型串;長識別字 | 0.011 秒 | 0.022 秒 |
| `_SO_DECL_RE` | 型別串;長名;長空白 | 0.008 秒 | 0.016 秒 |
| `_SO_IDENT_RE` / `_SO_CONST_RE` / `_SO_NAMED_RE` | 長識別字、`A.B` 鏈 | 0.002 秒 | 0.004 秒 |
| `_SO_KT_TMPL_RE` / `_SO_KT_NAME_RE` / `_SO_ESC_RE` | `${`、`fun 中文`、`\u` | 0.018 秒 | 0.028 秒 |
| `_SO_ZH_NUM_RE` / `_SO_FILLER_RE` / `_SO_CS_ATTR_PAT` / `_SO_TESTISH_RE` | 各自最壞串 | 0.001 到 0.006 秒 | 0.001 到 0.011 秒 |
| `_SO_TOK_RE`(逗號鏈) | `1` 加 `,000` 重複再接 `0` | 見 F1(4 萬字 3.27 秒、8 萬字 16.69 秒) | 平方級 |

## 固定席
- 下列固定席筆記:`lumos-cli-read`、`guard-kill`、`pitfalls-code-loop`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop`、`loop-convergence-recording`。這份改動只新增 `spec-origin` 指令、在規格閘與 `spec-trace` 多印一段,規格閘回傳碼不變。我沒有看到它動到這些合約行(search 預設濾網、`guard kill` 回傳碼與 JSON 純度、`re-inject`、代碼審綁定測試閘、處置閘第五步)。
- 唯一的交集是 `spec-gate` 現在會多花時間:最壞(F1 到 F3 的輸入)30 秒以上;一般計劃約 0.65 秒。

最高等級:major(F1、F2、F3 為修補造成的新問題;F4 到 F7 為原有漏查,屬 minor)。

席名:資源-sonnet。實驗目錄 `/tmp/lumos-seat-work/code-標明細節是誰說的/資源-sonnet` 已刪。
