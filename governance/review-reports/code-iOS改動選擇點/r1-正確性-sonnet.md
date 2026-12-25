severity: major

## F1 合約測試閘跑 Swift 測試時「逾時連子孫一起收」沒有測試守住

severity: major

blocking: 是,驗收行為可以被改壞而測試照綠

引句:「return key, (*_kill_run(key[1], key[0], limit, keep_re=keep, started=procs, nowatch=False, **lkw), None)」

依據: repro: 在複本把 file: `scripts/lumos:100153` 的 `**lkw` 換成 `extra_env=lkw.get("extra_env")`(只丟掉 `tree`),清 `scripts/__pycache__` 後跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_sw_choice_derived_data`

```
9 passed, 0 failed
```

- **哪裡沒守**:計劃要求修正關卡與合約測試閘跑 Swift 測試時,逾時或中斷也要連子孫一起收。S10 的測試只走 `guard kill` 與 `choice-kill`;S11 走到 `_run_bound_tests`,但只驗建置資料夾。
- **壞在哪**:之後有人改壞這行,推送閘上 Swift 測試逾時或中斷後,Xcode 另開群組的編譯程序會留在背景,繼續寫建置資料夾、吃處理器,沒有測試會紅。
- **範圍限制**:我只跑了上面這一組;舊測試沒有全跑。
- **怎麼改**:在 S10 或 S11 的測試加一條,經 `_run_bound_tests` 跑 `swift-xctest` 綁定,斷言 `_kill_run` 收到 `tree=True`;或照 S10 既有做法生一個另開群組的子程序,逾時後確認它不在。

## F2 同一行兩個呼叫時,刪第一個會產生編不過的壞法

severity: minor

blocking: 否,屬誤擋,有放行出口

引句:「return [(s, e, b"")]」

依據: repro: 用 `_sw_tables` 加 `_cse_cands` 對 `run { save(); dismiss() }` 列全部候選,各自套用後跑 `swiftc -typecheck`

```
L5 SW-23 delete rc=1 | ['run { save(); dismiss() }  =>  run { ; dismiss() }'] |  ';' statements are not allowed
L5 SW-23 delete rc=0 | ['run { save(); dismiss() }  =>  run { save();  }'] |
```

- **輸入**:`Button("OK") { save(); dismiss() }` 這類單行閉包,或 `h(); h()`。
- **走到哪**:刪陳述只刪呼叫本身,留下開頭的 `;`,而且排第一的正是壞掉的這個。
- **壞在哪**:Swift 這一列沒有合批編譯換候選,該行會判「壞法編不過」,也就是跑不出結果而擋推送,合法的第二個候選不會被試到。
- **怎麼改**:刪掉的陳述後面緊接 `;` 時,把分號一起刪。

## F3 ⚠ 以 `Testing` 結尾的正式功能資料夾整個不挑

severity: minor

blocking: 否,是計劃寫明的取捨,但漏看時沒有任何提示

引句:「_SW_TEST_DIR_RE = re.compile(r"(?:Tests|Tests?(?:Kit|Helpers?|Utils?|Utilities|Support|Foundation)|Testing(?:Support)?)$")」

依據: repro: 對路徑直接呼叫 `_sw_choice_test_name`

```
Sources/ABTesting/Variant.swift test_extra= True
FirebaseABTesting/Sources/A.swift test_extra= True
Sources/LoadTesting/R.swift test_extra= True
Sources/ABTest/V.swift test_extra= False
```

- **壞在哪**:`ABTesting/` 是常見的產品功能名(A/B 測試)。裡面的正式碼改了不會被挑,推送閘放行。
- **測試沒蓋到**:現有測試只驗 `ABTest/` 照挑、`LoadTesting.swift` 這個檔名照挑,沒驗 `…Testing/` 資料夾。
- **怎麼改**:`Testing`、`TestingSupport` 改成整段資料夾名相等才算,或把這個取捨寫進技能手冊並指向 `choice` 設定。

## 圖譜鏡頭

派工尾端附的是逾時說明,所以用 `lens.txt`。

- **guard-kill**:判定優先序與 `--json` 輸出的程式沒有被改。多印的 `FAILED` 那一行進的是測試子程序的輸出,不是 lumos 的 JSON。新參數只有 Swift 平台非空。依讀碼判斷不破壞,既有合約測試我沒跑。
- **bound-tests-gate**:紅綠與「跑過證據」的判法沒變,Swift 只多帶 `tree` 與建置資料夾。不破壞合約;`tree` 缺測試見 F1。
- **lumos-cli-read、lumos-cli-lifecycle、loop-convergence-recording**:search 濾網、re-inject、收斂記帳都沒被這包 diff 碰到。
- **pitfalls-code-loop**:這包沒改分級判定,只改選擇點的語言表與執行路徑。
- **測試假綠形態**:新測試有前置斷言(例如 S8 的 `★前置★`),缺口見 F1。
- **測試執行器**:`test_lumos.py` 只增改測試,沒動執行器。
- **超出上限只列名的節點**:我沒逐篇讀,不下判斷。
- **殘留問答**:`git diff --stat` 尾段沒看到 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`。這個清單只印了尾端 40 行,所以這一點只算部分確認。

## 其他查過的項目

- 用 `swiftc -typecheck` 跑過多組換運算子與 `??` 換 `!` 的輸入,含中文、註解、多行、可選鏈、`try?` 與 `await`。除 F2 外,只看到 `String` 的 `+=` 換 `-=` 編不過,那會走「壞法編不過」,屬設計內。
- 實驗複本的目錄已刪。

最嚴重等級 major,blocking 1 條。
