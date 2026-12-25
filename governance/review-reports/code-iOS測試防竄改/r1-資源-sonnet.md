severity: major

## F1 `#if` 條件裡一長串底線,每支新測試都重跑一次平方級正則
severity: major
blocking: 是,檔案在所有大小上限內就能讓檢查跑幾分鐘以上,時間預算也管不到單支函式裡面
引句:「_TG_SW_ENV = re.compile(r"!|&&|\|\||[()\s]|(?:os|canImport|swift|compiler|arch|targetEnvironment|hasFeature|hasAttribute|_\w+)」
依據: repro: 在 `/Users/enzo/harness/lumos-ios-testguard` 跑 `python3.14 -B -c 'import runpy,time; L=runpy.run_path("scripts/lumos",run_name="lm"); T=time.process_time; f=lambda n:(lambda h,t:(L["_tg_test_rules"]((lambda tf:(L["_tg_text_rows_cands"](L["_TG_TEXT_LANGS"]["swift"],[("swift","T/ATests.swift","T/ATests.swift","x")],{("base","T/ATests.swift"):"",("head","T/ATests.swift"):h},tf,{},{}),tf)[1])([]),{},{}),print(n,"tests","%.1fs"%(T()-t))))("import XCTest\nfinal class A: XCTestCase {\n#if "+"_"*19000+"\n"+"".join("func testA%d() { XCTAssertTrue(a) }\n"%i for i in range(n))+"#endif\n}\n",T()); [f(n) for n in (1,3,6)]'`
```
1 tests 3.7s
3 tests 10.9s
6 tests 22.4s
```
- **輸入**:一行 19000 字的 `#if ____…`(低於 2 萬字上限),包住幾支新測試。
- **走到哪**:`_tg_sw_not_run` → `_tg_sw_if_reasons` → `_TG_SW_ENV.sub`。
- **壞在哪**:
  - `_\w+` 沒有詞首限制,從每個底線起點各掃到尾再失敗。單次 5000、10000、19000 字分別是 0.26s、1.04s、3.75s,長度加倍、時間變四倍。
  - 沒有快取,每支新測試重算一次。檔案約 20KB 加 100 支測試,推算超過 6 分鐘。
- **改法**:改成 `(?<!\w)_\w+`;同一個條件字串的判定結果快取起來。

## F2 插值裡一串 `#` 讓剝字串變平方級,非測試檔也中,時間預算擋不住
severity: major
blocking: 是,一支 390KB 的 `.swift` 檔單次掃描 4 秒,一次比對掃很多次,超過截止時間照樣跑完
引句:「_SW_INTERP_STOP = r'#*"|[()]'」
依據: repro: 在 `/Users/enzo/harness/lumos-ios-testguard` 跑 `python3.14 -B -c 'import runpy,time; L=runpy.run_path("scripts/lumos",run_name="lm"); T=time.process_time; [(lambda s,t:(L["_tg_sw_is_test_text"](s,"App/Gen.swift"),print(k,"行",len(s)//1024,"KB","%.1fs"%(T()-t))))("let a = \"\\(\n"+("#"*19999+"\n")*k,T()) for k in (5,10,20)]'`
```
5 行 97 KB 1.0s
10 行 195 KB 2.2s
20 行 390 KB 4.2s
```
- **輸入**:一個沒收尾的 `"\(`,後面每行 19999 個 `#`。
- **壞在哪**:
  - `_SW_CODE_STOP` 有 `(?<!#)` 擋住中段起點,這條沒有。單行內長度加倍、時間約四倍。
  - 沒收尾的插值讓整支檔停在「插值」狀態,每一行都走這條正則。
  - 上限 5MB,推算單次掃描約 50 秒。`is_test`、`_tg_sw_prep`(三次)、兩版各跑一遍。
- **時間預算**:只在檔與檔、函式與函式之間檢查。端到端實測:臨時 repo 改一支 1.2MB、61 行的非測試檔 `App/Gen.swift`,呼叫 `_tg_analyze(deadline=現在+5 秒)`,牆鐘 13.7 秒(CPU 12.4 秒)才回來。回傳的是「讀不出紅燈版」的錯誤,沒有當成乾淨放行。
- **沒有預算的路**:`test-guard` 指令呼叫 `_tg_analyze` 完全不帶 deadline(file: `scripts/lumos:78254`)。
- **改法**:改成 `(?<!#)#*"|[()]`。`_tg_sw_lit` 裡的 `#*\"+` 是同一形狀(19000 個 `#` 要 1.5s),一起改。

## F3 巢狀寫法每一層都存一份內層全文,時間與記憶體平方成長
severity: minor
blocking: 否,要刻意堆幾千層巢狀才觸發
引句:「cond = _tg_cs_squash(keep, mask, *sp[0]) if sp else ""」
依據: repro: 對 n 層巢狀 `XCTSkipIf(` 呼叫 `_tg_sw_test_hits`(`_tg_sw_parse` 之後)
```
2000 層 25KB 1.2s  身分字串合計 22M 字
4000 層 50KB 4.6s  身分字串合計 88M 字
8000 層 101KB 18.6s 身分字串合計 352M 字
```
- `_tg_sw_traits` 的巢狀 `.disabled(if: .disabled(if: …` 同形:8000 層、132KB 時程序 maxrss 到 1.8GB。
- 巢狀 `XCTAssert(`:2000 層、25KB 要 7.4s。
- **改法**:進身分字串的條件先截長,或改存雜湊。

## F4 `#if` 巢狀乘上測試數,記憶體上 GB
severity: minor
blocking: 否,要上千層 `#if` 巢狀
引句:「ih = ifs[bisect.bisect_right(if_pos, m.start()) - 1][1] if if_pos and if_pos[0] <= m.start() else ()」
依據: repro: n 層 `#if` 包 n 支測試,走 `_tg_text_rows_cands` 加 `_tg_test_rules`
```
500 25 KB 2.2s maxrss 663 MB
1000 51 KB 8.8s maxrss 1046 MB
```
- 2000 層加 2000 支測試:超過 50 秒被我中斷,maxrss 3.2GB。
- 每支函式複製整串條件,`_tg_sw_if_reasons` 再逐條跑正則。
- **改法**:條件巢狀設上限,超過就列 `tq/unparsable`。

## F5 很多檢查寫在同一行時,每個檢查都重切到行尾
severity: minor
blocking: 否,一般排版一行一個斷言,不會觸發
引句:「t = texts.get(p) or _tg_cs_squash(f["kraw"], f["kmask"], p, e.start() if e else len(f["mbody"]))」
依據: repro: 每行 1800 個 `a.verify() `,呼叫 `_tg_sw_locked`
```
10 lines 193 KB 8.9s
20 lines 386 KB 17.7s
```
- `.verify(` 這類等待與輔助呼叫不受 `_TG_MAX_STMTS` 限制。
- 每支改過的既有測試都會走到,不需要有 `#if`。
- **改法**:擷取長度套 `_TG_MAX_STMT_CHARS`。

## F6 超長行上限在判「是不是測試檔」之後才套
severity: minor
blocking: 否,要單行數 MB
引句:「if not (spec["is_test"](b, old or "") or spec["is_test"](h, new or "")):」
依據: repro: 單行重複 `` `a` `` 後呼叫 `_tg_sw_is_test_text`
```
585 KB 1.7s
1171 KB 6.3s
2343 KB 23.8s
```
- `_tg_cs_compared` 那條路也完全不抹長行。
- 反引號分支每一對都 `txt.find("\n")` 掃到檔尾,所以是平方級。
- **改法**:先抹長行再判,或換行位置記下來重用。

## F7 另外三處平方級
severity: minor
blocking: 否,三者都要不自然的輸入
引句:「if not name.startswith("test") and (_TG_SW_ASSERT.search(blank, body_s, end) or _TG_SW_WAIT.search(blank, body_s, end)):」
依據: repro: 分別呼叫 `_tg_sw_parse`(巢狀區域函式)、`_tg_sw_returns`(長條件標頭配很多 return)、`_tg_plan_cands`(測試名全是斜線)
```
helpers  1000 0.8s / 2000 3.1s / 4000 12.6s
returns  1000 0.4s / 2000 1.7s / 4000 6.6s
plan     50000 0.4s / 100000 1.8s / 200000 7.0s
```
- **巢狀函式**:每層都掃整個本體。
- **提早離開**:每個 `return` 重切一次區塊標頭,切完才 `[:300]`。
- **測試計劃檔**:`fresh` 對每個 `/` 切一次前綴。另外,長類別名乘很多方法會複製很多份:118KB 的檔到 669MB。

## 鏡頭逐項

- **正常大小沒問題**:
  - 4000 支測試約 0.4s,4000 個型別 0.4s,8000 句斷言的長函式 0.3s。
  - 8000 列參數 0.1s,約 2 萬行、517KB 的一般測試檔 0.8s。
  - 同名類別 8000 個時父型別聯集 1.1s。
- **F1–F7 的觸發輸入全是刻意造的**:若照本 repo「不審 AI 刻意偽造」的範圍收窄,F1、F2 可由編排者降級。F2 的「時間預算管不到單支檔」不受輸入是否刻意影響。
- **大小上限**:
  - 單檔位元組與行數上限經 `_tg_read` 對 Swift 有接上,總量上限是每種語言各一份。
  - 斷言上限只管敘述,不管等待與輔助呼叫(F5)。
  - 長行上限接得太晚(F6)。
- **逾時的回報**:檔與檔之間逾時會丟 `TimeoutError`,我沒看到被當成乾淨放行的路。
- **子程序、暫存、快取**:
  - 這包沒有新增子程序或暫存檔。
  - 三個 `lru_cache` 限 2 萬筆,但不限位元組;指令是短命程序,不另列。
- **併發**:依指示不看。

## 固定席節點

- `guard-kill`:不影響,這包沒碰 guard kill 的回傳碼優先序與 `--json` 輸出路徑。
- `lumos-cli-read`:不影響,沒碰 search 的 superseded 濾網。
- `pitfalls-code-loop`:只改 `_cl_say_lint_ok` 的一句文字,分級與留痕邏輯未動。
- `bound-tests-gate`:不影響,合約測試實跑那段沒改。
- `測試假綠形態`:它約束修 bug 的翻紅釘。測試不在我這包,未核。
- `lumos-cli-lifecycle`:不影響,沒碰 re-inject。
- `測試執行器`:牽連的只有測試檔,不在我這包。
- `loop-convergence-recording`:不影響,沒碰收斂記帳。
- 只列名的其餘節點:沒有正文可對照,這包的 hunk 限於測試比對、剝註解入口與「沒看的檔」提示,未見牽連。

實驗全在自己的臨時目錄,做完已刪掉那一層;唯讀 repo 沒有改動。

最嚴重等級:major;blocking 2 條(F1、F2)。
