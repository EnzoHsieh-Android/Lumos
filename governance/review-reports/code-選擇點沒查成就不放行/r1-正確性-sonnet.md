severity: major

### F1 規則包在使用者的檔上回了型錄沒有的列號時,推送端當成查過放行
severity: major
blocking: 是
file: `scripts/lumos:118250`
引句:「lines, self.tool = res["lines"], res.get("version") or self.tool」
依據: repro: 見下方腳本(臨時 repo,`PYTHONDONTWRITEBYTECODE=1 python3.14 exp.py <空目錄>`)

```
# 載入 scripts/lumos 為 m。
# 臨時 repo:main 有 .lumos/config.json={"test_profile":"kotlin-junit"}、docs/p-knowledge/Systems/x.md、空的 Vm.kt;
# feat 分支在 src/main/kotlin/Vm.kt 加 `return a < b`,然後 chdir 進 repo。
orig = m._choice_scan_parse
def parse(raw, names, texts, lang="kotlin"):
    for n, rel in names.items():          # 只對使用者的檔多回一筆 ZZ-1,對照樣本不受影響
        if rel.endswith("Vm.kt"):
            raw += "\n" + json.dumps({"ruleId":"ZZ-1","file":"src/"+n,"range":{"byteOffset":{"start":0,"end":1},"start":{"line":0},"end":{"line":0}}})
    return orig(raw, names, texts, lang)
m._choice_push_round(r, "main..HEAD")    # 先不打樁跑一次,再令 m._choice_scan_parse = parse 跑一次

輸出:
=== 正常 ===  擋下條數 1:[選擇點] 無規格 1 行…
=== 打樁 ===
[spec-gate 推送前] 選擇點:改到的行沒有挑得出壞法的(例如只改了 log、import),這次不用處置
[spec-gate 推送前] 選擇點對帳:改到 1 支——不用查 1(不用查的理由:改到的行挑不出壞法 1)
擋下條數 0  state=不用查  no_light=False
```

- **走到哪裡**:`_choice_compute` 在 `scripts/lumos:111727` 接住 `_ChoiceTableBroken`,只把它記進 `res["table_bad"]`,並把該語言從 `tables_ok` 拿掉。那個語言的檔既不在 `lines`,也不在 `unverified`。
- **壞在哪**:`look()` 和 `recheck()` 從不讀 `table_bad`。`lines()`(118304)於是把這些檔記成「改到的行挑不出壞法」,推送放行,帳上寫「不用查」,還可以降成 light。
- **回歸**:主線的 `_choice_push_scan` 有 `if t_bad:` 這條擋下路,這次拿掉了。同一份 diff 的逐檔放行指令仍檢查 `_choice_tables_state(res)`,只有推送端漏掉。
- **逐檔放行那條路**:有放行的檔走 `recheck()`,讀程式看 `why is None` 會印「這次查得了,放行不算數」,然後同樣當成挑不出壞法。
- **觸發範圍** ⚠:對照樣本要掃得過,靜態讀表也要沒抓到這個列號。我沒有驗證靜態讀表能攔下哪些規則包錯配。
- **測試**:`test_114` 只在 choice-points 驗了 ZZ-1 回報表壞,推送端的「型錄表壞」測試走的是靜態讀表,我沒找到推送端的執行期案例。

### F2 要掃的語言少於要求的語言時重讀改動,一支怪檔名讓整批沒查成,逐檔放行走不通
severity: minor
blocking: 否
file: `scripts/lumos:118242`
引句:「self.scan_langs = self.tools([x for x in req if any(_choice_lang_of(r) == x for r in changed)])」
依據: repro: 臨時 repo 宣告 Kotlin 與 C# 兩個平台;feat 分支改 `Vm.kt`、新增檔名含引號的 `a"b.kt`、改一支非 UTF-8 的 `A.cs`;呼叫 `_choice_push_round(r,'main..HEAD')`

```
[spec-gate 推送前] 選擇點對帳:改到 3 支——沒查成 3
[選擇點] 沒查成·環境:語法樹掃描或讀檔失敗:有一支 .kt 的檔名讀不出來(…)(3 支檔)
[選擇點] 沒查成·單一檔:2 支檔查不了(2 支檔)
```

- **走到哪裡**:`req` 是 (kotlin, csharp)。C# 只有那支壞編碼檔,不在 `changed` 裡,所以 `scan_langs` 只剩 (kotlin,)。
- **壞在哪**:快取鍵因此對不上,`_choice_compute` 重跑 `_choice_changed`,而且沒帶 `bad_names_ok=True`,於是整批丟例外。
- **後果**:正常的 `Vm.kt` 沒被查。訊息叫人逐檔放行那兩支,但放行後重讀照樣丟例外(讀程式判斷,沒有實跑放行後那一次)。只能改檔名或單次略過,跟條款 S10「逐檔放行應真的走得通」不符。
- **同一成因**:`recheck()` 用 `(lang,)` 單一語言呼叫 `compute`,在多語言推送時也會重讀(讀程式判斷)。

### 固定席與證據包
- **bound-tests-gate、code-loop 守衛 main-direct 盲區**:不破壞。`--choice-only` 是帶旗標才走的獨立分派,一般的 `code-loop check` 流程照跑。
- **guard-kill**:我這包沒改 `guard kill` 的 rc 優先序或 `--json` 輸出。
- **lumos-cli-lifecycle、lumos-cli-read**:我這包沒碰 re-inject 或 search。
- **pitfalls-code-loop**:light 降級的條件多了 `no_light`,只會更嚴。F1 那條路除外,因為它的 `no_light` 是 False。
- **測試執行器、測試假綠形態**:我這包不含測試執行器的改動。F1 是測試沒蓋到的路徑。
- **其餘只列名的節點**:沒有逐篇讀;就我這包的改動範圍,沒看到會影響它們的地方。
- **新增殘留**:沒有新增。`f56fbe08d2b7..HEAD` 對 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 的 diff 是空的。
- **證據 Ecb762a4d1c3a**(`scripts/lumos:49069`,資源):那一行只把讀 `LUMOS_TTY` 改走 `_env_test_only`,開檔與回傳 fd 的方式沒變,不影響。

最高等級:major
