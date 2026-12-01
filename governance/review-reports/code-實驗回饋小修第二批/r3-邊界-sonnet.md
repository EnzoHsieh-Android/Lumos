severity: major

lens 為邊界可執行、預設輸入惡劣。我在 `b909ea3cc` 的 `--shared` 複本裡真跑了。暫存目錄已用字面絕對路徑刪除,沒有背景程序。固定席節點檔 `fx2-lens-r3.txt` 我沒有讀,所以圖譜鏡頭那題這份報告不答。

**已驗證沒問題的路:**
- seat-check 的字串欄位(席名、字串型的 lens 與 round、材料路徑、引句、`--seat`)餵孤立代理字元、ESC、OSC、U+202E、U+2028、U+0085、零寬字元、換行、5000 字長串、10 萬字 `--seat`。文字、`--json`、`--ledger` 三條路都沒崩,輸出裡沒有原始控制位元組。
- 巢狀深度 500、900、990、1100、10 萬層(放在頂層、lens、seats 內)全部 rc0 或 rc2,沒有 traceback。5000 萬字的席名也過。
- 壞 JSON:空檔、BOM、NaN、`1e999`、`materials` 非陣列、元素含 NUL 或是巢狀陣列,都是 rc2 並印出訊息。
- roster 的 seats 形狀:空陣列、null、字串、dict、混雜元素、seats 與 auditor 並存、頂層陣列、純量、壞位元組、20 萬層巢狀,都沒崩。這 14 種形狀的跳過與計入行為也正常。
- lint-new 起點的 16 種寫法:縮寫、大寫、完整 40 碼、兩點、三點、前後空白、`4b825dc..`、`--output=` 注入、全零、換行夾旗標,都沒崩,也沒有寫出檔案。這次因為複本沒宣告檢查工具,只走到 `no-config`,空樹改寫的後續沒有端到端驗到。
- `git mv` 搬走、搬進、改名、改回:`_sc_judge` 對搬走的 hook 看舊路徑、搬進 hook 目錄看新路徑、工具 hook 改名都照預期點名,「改名又改回」的整段範圍則無改動、不判。

## E1 seat-check 的跳脫只管字串,非字串的 round、lens、seat 帶孤立代理字元照崩
severity: major
blocking: 是
file: `scripts/lumos:39996` 的 `esc` 只處理 `isinstance(v, str)`;`:40021` 的 `print(json.dumps(out, ensure_ascii=False))` 與 `:40010` 一帶的 `f.write(json.dumps({...}, ensure_ascii=False))` 沒有第二道。
失敗場景:派工單的 `lens` 是物件、陣列,或 `round`、`seat` 是陣列,內含 `\udc80`。JSON 文字裡寫 `"\udc80"` 是合法的,`json.loads` 收得下。`esc` 原樣放行,`json.dumps(..., ensure_ascii=False)` 輸出裸代理字元。`--json` 的 `print` 丟 `UnicodeEncodeError` traceback、rc1;`--ledger` 的 `f.write` 丟同一個例外,而 `except OSError` 接不住。帳檔已被 `open(..., "a")` 建出來(0 位元組)或只寫了前幾筆。這正是第一輪 E2 說要修的崩潰,只是換到非字串值上。文字模式不印這些欄位,所以不崩。
重現(在 repo 內執行,複本已刪):
```
echo "hello" > matB.txt; echo "引句:「不在材料裡的句子」 matB.txt" > repB.md
python3.14 -c 'import json;json.dump({"round":"r1","lens":{"k":"\udc80"},"seat":"x","materials":["matB.txt"]},open("dC.json","w"))'
python3.14 scripts/lumos seat-check --dispatch dC.json --json repB.md   # traceback,rc=1
python3.14 -c 'import json;json.dump({"round":["\udc80"],"materials":["matB.txt"]},open("dB.json","w"))'
python3.14 scripts/lumos seat-check --dispatch dB.json --ledger L.jsonl repB.md   # traceback,rc=1,L.jsonl 為 0 位元組
```
同一個洞的另一面:非字串值裡的 U+2028、U+0085 不會被 `json.dumps` 跳脫。`--ledger` 寫出的一行帳,拿 `str.splitlines()` 讀會被切成兩筆。
修法:跳脫改成遞迴處理 dict、list 的鍵與值;或在 `json.dumps` 之後再過一次 `_kill_esc`;或把 `ensure_ascii` 改回預設。
引句:「    def esc(v):
        return _kill_esc(v) if isinstance(v, str) else v」

## E2 `_sc_judge` 讀錨點清單,`anchors` 不是物件時丟 TypeError,閘整個崩
severity: minor
blocking: 否
file: `scripts/lumos:16715`。補丁把例外清單加到 `(OSError, ValueError, AttributeError, RecursionError)`,仍漏了 `TypeError`。
失敗場景:`governance/anchor-baseline.json` 的 `"anchors": 5`、`true` 或 `1.5`,`for k in <非可迭代>` 丟 `TypeError`,小改動閘 traceback。這是 fail-closed(推送被擋),不是放行;而且錨點檔由工具產生並簽章。上一輪補的「超深巢狀當成讀不到」只補了一種例外。
重現:`_sc_judge(Path(rr), files)` 配 `{"anchors": 5}`,得 `TypeError: 'int' object is not iterable`。
引句:「    except (OSError, ValueError, AttributeError, RecursionError):   # 超深巢狀當成讀不到(代碼審 r2 E2 同類)」

## E3 ⚠ 檔名含 TAB 的新增 hook 不進改動清單,裁判檔判斷整個看不見(這次補丁沒動這段,但 `judge` 的輸入靠它)
severity: minor
blocking: 否
file: `scripts/lumos:16652`-`16660` 的 `_sc_changed_files`。`-z` 的 numstat 對一般檔印 `la\tld\t路徑\0`,路徑含 TAB 時 `split("\t")` 得 4 欄,落進 `else: continue` 被丟掉。
失敗場景:新增 `scripts/hooks/a<TAB>b.py`,`files == []`,`_small_change_check` 的 `if not files: return []` 直接過。我跑出 `_sc_changed_files` 回空清單。換行檔名則照常進清單。改名的那條路因為舊新路徑各自成欄,不受影響。單人單機下檔名放 TAB 的動機弱,所以降到 minor 並標 ⚠。
引句:「    judge = list(dict.fromkeys(p for f in files for p in (f[0], f[4]) if p in anchors or p.startswith("scripts/hooks/")))」

## E4 roster 的席名原樣印出,孤立代理字元會讓 `loop status --roster` 崩(原本就有,這次的形狀擴充讓更多路徑走到)
severity: minor
blocking: 否
file: `scripts/lumos:23103` 的 `席名 {a} 沒帶模型尾碼`、`看不出 {a} 是哪一家`、`命名歧義——{a}`。基準版 `a6074273a` 就有這幾行。
失敗場景:派工快照 `{"seats":[{"auditor":"\udc80\x1b[31mzz"}]}`,`_roster_observe` 印到「看不出 … 是哪一家」時丟 `UnicodeEncodeError`。註解寫它是「advisory 恆不影響 rc」,實際會崩。我直接呼叫 `_roster_observe` 重現。同一行也不跳脫 ESC。
引句:「    不在材料裡的句子」那類是引句錨定用;這條沒有 diff 對應行可逐字引,依規則自降,只列為 ⚠ 的既有問題:`_roster_dispatch_entries` 現在對 auditor 欄位做到的處理是 `auditors.append(a if isinstance(a, str) else None)`

最嚴重 severity:major;blocking 共 1 條
