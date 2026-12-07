severity: minor

我主審測試包(`r1-pack-T.patch`),照鏡頭 1 做了改壞實驗。所有實驗都在臨時目錄的副本裡跑,沒動 `/Users/enzo/harness/lumos-csharp-l2b`。新測試大多抓得到錯,只有兩處改壞測試照綠。臨時目錄已用字面指令刪掉。

## 改壞實驗結果

下面這些改壞,測試都轉紅:

| 改壞 | 結果 |
|---|---|
| `test_quality.junit` 的 `except LookupError` 換成別的例外(同步更新 `_TEST_QUALITY_BUNDLE_DIGESTS`,否則會因為配套指紋不符而紅,那不算數) | `t_cs_choice_fix6_junit_unknown_encoding` 10 條紅,只有「正常 UTF-8 檔照讀」那條綠 |
| `_choice_lang_live` 的 `<=` 改 `<` | `t_cs_choice_fix6_live_lang_one_judge` 3 條紅 |
| `_CHOICE_RUN_ENV_USER_FIRST` 拿掉自己那個名字 `DOTNET_GCHeapHardLimit` | `t_cs_choice_fix5_gc_heap_limit`、`t_cs_choice_run_env` 的 S17 紅。`fix6_gc_limit_aliases` 自己只掃另外三個名字,這個名字靠舊測試守住 |
| CS-60 拿掉指派左邊排除 | S4、S2 紅 |
| CS-58 允許空引數 | S2 紅 |
| CS-48 拿掉「後面緊接 ThenInclude 不收」 | S3 紅 |
| CS-56 拿掉「本來就是 1 不收」 | S2 紅 |
| CS-59 的 constraint 放行 AwayFromZero | S4 紅 |
| CS-53 接收者限定、CS-52 與 CS-55 的運算式本體與 lambda 排除 | `t_cs_choice_biz_expr_body` 紅 |

另外,把 Serilog 規則的 `sl-fc4` 換成 `sl-fc1`,`t_cs_choice_fix6_serilog_arid_structure` 紅在 `ForContext<A>().ForContext("a", Foo(1)).Write(...)` 那行,所以 ForContext 的段數不是完全沒人守。

## findings

### t1 ForContext 段數改三或改二,測試照綠
severity: minor
blocking: 否
引句:「'this._logger.ForContext<A>().ForContext("a", Foo(1)).Write(LogEventLevel.Debug, "z");']」
file: `scripts/test_lumos.py`(`t_cs_choice_fix6_serilog_arid_structure`,patch 內第 167 行)、`configs/ast-grep/csharp-choice/rules-arid/arid.yml:80`
具體失敗場景:這支測試宣稱守「最多四段」。計劃 `Projects/CSharp選擇點回指_計劃.md` 第 296 行與 `Systems/csharp規則包.md` 第 49 行也寫了「最多四段」。但「命中」那一組裡最長的鏈只有兩段 ForContext,反例是五段。三段和四段都沒有正例。
重現:在副本把 `arid.yml` 的 `serilog-call` 兩處 `any: [{matches: sl-base}, {matches: sl-fc4}]` 改成 `sl-fc3`,跑 `python3.14 scripts/test_lumos.py -k serilog`,結果 `34 passed, 0 failed`。
真實行為:我另外用 `ast-grep scan` 驗過,現在三段和四段都判成乾行、五段不是,跟文件一致。沒有現行行為錯誤,只是少了守衛。
建議:補一條三段正例和一條四段正例。因為改壞只會多挑,不會漏掉壞法,所以我判 minor。

### t2 推送前「計劃都早於生效日」提醒走的生效日判斷,沒有測試守
severity: minor
blocking: 否
引句:「推送前「碰到的計劃都早於生效日」那一行提醒(_choice_push_scan 裡)要走完整套掃描才到得了,這裡不驗(改回內聯比較行為相同,變異存活)。」
file: `scripts/lumos:88727`(`_choice_lang_live(lang)` 的第四個呼叫處)
具體失敗場景:這支測試標題和文件宣稱「四處生效日比較都呼叫同一支」,實際只驗到手動入口、誠實層、推送前開關三處。我把第四處改成內聯的 `_choice_lang_since(lang) < _choice_today()`,跑 `-k t_cs_choice_r1fix`,結果 `65 passed, 0 failed`。生效日剛好等於今天時,這一行提醒會漏印,但沒有測試看得到。
補充:測試作者自己在 docstring 承認了這個缺口。既有的 `t_cs_choice_r1fix_old_plans_reminder` 只用 2026-06-01 對今天 12-06,碰不到邊界。我判 minor,因為影響只是一行提醒,而且缺口已明文。
建議:在既有那支測試裡加一條「生效日等於今天」的情境,或把 `m._choice_lang_live` 換成一律 False,看提醒是否跟著消失。

### t3 沒裝 ast-grep 時,S2 靜默通過,其他新測試記成跳過
severity: minor
blocking: 否
引句:「print("    (沒驗到:本機沒裝 ast-grep,S2 真掃那一半略過)")」
file: `scripts/test_lumos.py`(`t_cs_choice_biz_samples`,patch 內第 1106 行)
具體失敗場景:`t_cs_choice_biz_samples` 在沒有 ast-grep 時只印一行就 `return`,算通過、不計入 SKIP。同批的 S3、S4、S6、S9、S10 在同樣情況下是 `raise _SrcOnly`,會計入 SKIP,`EXPECTED_SKIP_MAX` 預設 0,所以不會靜默。
風險:`_ktpack_sg()` 在 `CI` 環境變數存在且找不到 ast-grep 時會直接紅,所以 CI 不受影響。受影響的只有本機沒裝、也沒設 `CI` 的情況,S2 的真掃那一半會看起來是綠的。
建議:改成跟同批一致,拋 `_SrcOnly`。

## 其他鏡頭的結論

- **鏡頭 2(只是把實作重寫一次)**:`_CSB_S5_ROWS`、`_CSB_S5_SEGS`、`_CSB_S9` 的期望值是實作第一步釘下、或 w44 實跑留下的固定值,不是測試時從被測程式算出來的。S1、S2、S12、S13 的文件類斷言是對條款字面,不是重算。我沒找到循環論證的測試。
- **鏡頭 4(兩處既有期望)**:`47` 改 `69`(S1、S8)與「五個變數」改「六個變數」,都對應新增的 22 列和 `DOTNET_GCHeapHardLimit` 本來就在 `_CSR_KEYS` 的六個鍵裡,沒有放寬。
- **鏡頭 5(假輸入形狀)**:`encoding="foo"` 與 `encoding="rot13"` 的檔頭是真實形狀,`rot13` 的例外訊息跟 `foo` 不同,測試兩個都用了。S9 探針原檔取自卷證 bundle。
- **鏡頭 3(跳過)**:見 t3。

## pitfalls manifest 與固定席節點

- manifest 的 4217 條 claims 全是 `lint:ruff`,沒有 `source: "pitfalls-builtin"` 的條目,所以沒有題目要判真隱患或誤報。依派工詞,ruff 類不另報。
- 固定席節點全部判「不影響」:
  - `Systems/guard-kill` 的兩條 INVARIANT 管 rc 優先序與 `--json` 純度,這份測試沒碰那條路。
  - `Systems/bound-tests-gate`、`Systems/test-quality-cli`、`Systems/lumos-cli-read`、`Systems/lumos-cli-lifecycle`、`Systems/csharp規則包`、`Systems/pitfalls-code-loop`:被改動檔案雖然列在牽連檔裡,但測試包沒有改它們的行為。
  - `Systems/測試假綠形態` 的 INVARIANT 要求「還原翻紅釘要有前置斷言證明現場成立」。新的 fix6 測試都有:junit 那支檢查 `JUnitRejected(` 與錯誤碼,gc 那支檢查 `GC=[...]` 的子程序輸出。t2 的缺口不屬於這條。
  - 其餘「超出上限只列名」的節點,我沒有逐篇展開。
- 「這次新增的殘留算不出來」那一條:測試包裡沒有 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 的內容,我沒辦法逐條答這個問題。
