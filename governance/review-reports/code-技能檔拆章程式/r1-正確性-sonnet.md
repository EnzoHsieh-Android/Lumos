severity: major
model: claude-sonnet-5-6

claude-sonnet-5-6

`check.py` 的 `--skill` 多次參數沒找到程式 bug。給兩次、缺一支、沒給值、同一支給兩次這幾種走下來都合理。問題在測試:入口頁新寫的幾句硬規則沒有任何測試守,另有幾處覆蓋缺口。

## Findings

### F1. 入口頁留下的硬規則整段拿掉,相關測試照綠
severity: major
- **blocking:** 是
- **檔案與函式:** `scripts/test_lumos.py` 的 `_csskill_text`、`t_csharp_idioms_perf_evidence_section`、`t_csharp_idioms_perf_assume_section`、`t_csharp_idioms_privacy_section`、`t_csharp_skill_security_wiring_notes`
- **失敗場景:** 把 `csharp-idioms/SKILL.md` 做下面的改動:
  - 〈效能證據怎麼留〉整段換成只剩一個到 `performance.md` 的連結,「推送前只收次數、毫秒只當交付證據」消失。
  - 〈照假設檔寫查詢預算〉同樣只剩連結,「只提醒、不擋,也不能當背書」消失。
  - 「三條底線」換成只指路。
  - 「審查時查 `NoWarn`、關規則、拿掉分析器」整段刪掉。
- **為什麼要緊:** 這些是拆檔後刻意留在每次都會讀到的那一頁的規則。測試現在只驗附檔的全文,入口頁這份只驗有沒有連結和小節名。
- **建議改法:** 加一支只讀入口頁(不接附檔)的測試,把這幾句硬規則逐句釘住。
引句:「sec = _csperf_skill_section(text=_csperf_skill_text("performance.md"))」
依據: repro: 在 `git clone --shared` 出來的複本根目錄跑下列指令
```
python3.14 -I -c '
import re,pathlib
p=pathlib.Path("skills/csharp-idioms/SKILL.md"); t=p.read_text()
for h in ("效能證據怎麼留","照假設檔寫查詢預算"):
    t,n=re.subn(r"(## %s\n\n)[^\n]*"%h, r"\1見 [`performance.md`](performance.md)。", t); assert n==1
t,n=re.subn(r"(?m)^三條底線.*$","細節見 [`security.md`](security.md):回應不多給欄位、請求不直接綁實體、記錄檔遮罩。",t); assert n==1
t,n=re.subn(r"(?m)^審查時,改到專案檔.*$","",t); assert n==1
p.write_text(t)'
for k in t_csharp_idioms t_csharp_skill t_skill_reference_pointers; do env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k $k | tail -1; done

992 passed, 0 failed
24 passed, 0 failed
3 passed, 0 failed
```

### F2. 自檢不再讀 `performance.md`、`choice-points.md`,寫錯的規則標註照過
severity: minor
- **blocking:** 否
- **檔案與函式:** `check.py` 記的 C# 跑法、`_csskill_text`
- **失敗場景:** 在 `performance.md` 加一行「`cs-task-result`(型錄代號 SGC-99)」。`-k t_csharp_rulepack`、`-k t_csharp_idioms`、`-k t_csharp_skill` 全綠。這兩支附檔的內容拆檔前在 `SKILL.md` 裡,會被代號一致性檢查掃到。目前這兩支沒有任何代號,所以現況沒錯。
- **建議改法:** 筆記與註解記的跑法改成把帶內容的附檔全部用 `--skill` 給進去,`_csskill_text` 同步。
引句:「--skill skills/csharp-idioms/SKILL.md --skill skills/csharp-idioms/security.md --fp-must-hit --require-ignores」
依據: file: `configs/ast-grep/kotlin-android/check.py:2401`

### F3. 指路檢查只看緊接著的 `〈〉`,「〈A〉與〈B〉」的 B 不驗,現況就有一條指錯
severity: minor
- **blocking:** 否
- **檔案與函式:** `_skill_pointer_problems`
- **失敗場景:** `csharp-idioms/SKILL.md:283` 寫「`security.md`〈套件弱點稽核〉與〈相依套件弱點掃描當資安證據〉」。後面那一節不在 `security.md`,而在 `SKILL.md:190`。我把它改成〈根本不存在的節〉,`-k t_skill_reference_pointers` 照綠。
- **建議改法:** 讓節名串容許「、與和及」連接,並把第 283 行改成分得出兩節各在哪支檔。
引句:「bad += [f"{at}{name}〈{x}〉" for x in _re.findall(r"〈([^〉]+)〉", chain)」
依據: file: `skills/csharp-idioms/SKILL.md:283`

### F4. 代碼審目錄頁的「停手與護欄」搬到冷門章節,測試照綠
severity: minor
- 嚴重度附註(接成全文查是程式註解寫明的設計,所以不升級)
- **blocking:** 否
- **檔案與函式:** `_skill_doc_text`
- **失敗場景:** 把整節(含到頂停、記 `cap-decision`)從 `SKILL.md` 搬到 `old-snapshots.md`,那章只在快照超過 50 MiB 時才讀。`-k` 跑 `t_skill_reference_pointers`、`t_code_loop`、`t_cap_retro`、`t_finish_order`、`t_choice_docs`、`t_skill` 都沒紅。
- **建議改法:** 「必須在目錄頁」的幾條另外只讀入口頁驗。
引句:「return "\n".join([t] + [(p.parent / c).read_text(encoding="utf-8") for c in _CL_CHAPTERS])」
依據: file: `skills/lumos-code-loop/SKILL.md:31`

### F5. `scripts/lumos` 印給人看的指路還指向 `SKILL.md` 裡已搬走的節
severity: minor
- **blocking:** 否
- **檔案與函式:** `scripts/lumos` 第 1753、25932 行的訊息,第 46666 行的註解
- **失敗場景:** 凍結材料太大時,訊息叫人看「lumos-code-loop SKILL.md〈舊輪快照怎麼壓〉」和「SKILL.md〈收尾順序〉」。兩節現在分別在 `old-snapshots.md`、`finish.md`。「凍結材料」那行指令也搬到了 `freeze.md`。目錄頁的表還找得到,所以只是指路過期。
- **建議改法:** 三處改成章檔名。
引句:「`skills/lumos-code-loop/SKILL.md` 是目錄、`skills/lumos-code-loop/freeze.md` 接上派審前的修補材料準備」
依據: file: `scripts/lumos:1753`

### F6. 測試說明還寫「SKILL.md 凍結指令」
severity: minor
- **blocking:** 否
- **檔案與函式:** `t_code_loop_freeze_cmd_excludes_evidence_dir`
- **失敗場景:** 照翻紅釘去改 `SKILL.md`,找不到那條指令,它在 `freeze.md`。
引句:「翻紅釘:SKILL.md 凍結指令拿掉排除 → ①與⑥翻紅。」
依據: file: `scripts/test_lumos.py:62463`

## 實際改壞了哪些

| 改壞 | 結果 |
|---|---|
| F1 的四處一起拿掉 | 綠 |
| 只刪「三條底線」整行(連指路一起) | 紅(靠「指到 `security.md`」那條) |
| 個資對照表與三條底線整段搬到 `security.md` | 紅,但只紅在「秘密掃描」那一列那條 |
| `performance.md` 加錯的 SGC 標註 | 綠 |
| 第 283 行第二個節名改成不存在的 | 綠 |
| 指路的檔名與節名之間改用分號隔開,節名不存在 | 綠(說明文字已寫明看不到) |
| 目錄頁拿掉「3–4」那一列 | 紅 |
| 目錄頁連結改成 `intak.md` | 紅 |
| 「停手與護欄」搬到 `old-snapshots.md` | 綠 |
| 目錄頁第 2 步刪「派出去後不要動工作目錄」 | 綠(章節裡還有這句,不列 finding) |

## 圖譜鏡頭與範圍
- 這次沒附固定席節點(鏡頭計算超時),所以沒有逐條答。我看了三篇筆記的改動,沒發現跟程式行為相反的宣稱。`csharp規則包` 寫的「本體只留硬規則」目前沒有測試守,就是 F1。
- 只跑了 `-k` 子集,沒跑全套,也沒自己跑 `lumos impact`。改壞前的基線子集全綠。
- 我自己的席位目錄已刪。紅燈的測試另外留了 4 份現場在系統暫存區,指令限定我只能刪自己那一層,所以沒動,請編排者處理。都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:
  - `gctl-run-4na_rhr9`
  - `gctl-run-z4ol1quf`
  - `gctl-run-4fj8vejx`
  - `gctl-run-p5_9xoff`

全份最高等級是 major(F1)
