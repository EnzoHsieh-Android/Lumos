severity: minor

鎖檔 `…/4ecf9ce5….json.warming` 在我檢查時不存在,所以沒有東西可刪,也沒動它。

## 發現

### F1 不可見字元(Unicode 標籤字元、變體選擇符)能原樣印進給 AI 讀的輸出
severity: minor
blocking: 否
引句:「`t = re.sub("[\u2028\u2029\u200e\u200f\ufeff]", " ", _esc_clean(str(v), limit))`」
file: `scripts/lumos:50652`(`_pa_name`)、`scripts/lumos:50657`(`_pa_dirty`)、`scripts/lumos:22866`(`_out_clean`)

- **攻擊路徑**
  - 誰:陌生 repo 或消費專案的作者。
  - 從哪:`.lumos/perf-assumptions.json` 的表名、欄位名、不認得的鍵名;或 budget `--results` 結果檔的路由。
  - 送什麼:用 Unicode 標籤字元(U+E0000 區塊,Cf)把指令編成不可見文字;或用變體選擇符補充區(U+E0100 以後,類別 Mn)放進端點路由。
  - 拿到什麼:讀 `check` 或 `budget` 文字輸出的 AI 會看到使用者看不到的字。端點鍵或路由則由 `profile` 的 JSON 帶出,那份 JSON 是設計給 AI 寫查詢前讀的。
- **為什麼不判更高**:兩邊可見的字(表名最多 120 字、路由只能含非空白字元)本來就能放明文指令,所以多出來的只是隱蔽性。依派工詞錨判成輕微。
- **實測(兩版相同命令)**
  - 輸入:表名和不認得的鍵名都帶 28 個標籤字元,另有 ESC 與換行。
  - 修前、修後的 `check` 文字輸出,都含 56 個原樣的標籤字元;ESC 與換行已被換成空白,所以假「擋下:」換行行打不出來。
  - `check --json`:修前 84 個原樣,修後 0 個(修復有效)。
  - 端點鍵帶 28 個 U+E01xx 變體選擇符加 U+3164、U+2800、U+034F、U+115F:`check` 回 0,不報格式錯。修後 `profile` 的 JSON 整段原樣帶出 56 個變體選擇符。
  - 修前同樣原樣帶出,所以不是修補造成。
  - 同一個端點鍵若再加 U+00AD(軟連字號,Cf),修後被擋,可見 Cf 類那半有被擋住。
  - budget 結果檔路由 `/v\U000e0101x` 修後也被收下,文字輸出原樣印出。
- **範圍與缺口**:修補只收 Cf、Cc 與代理字元(`_json_special_re`)。表名、欄位名、不認得的鍵名在文字輸出只過 `_out_clean`,它刻意保留 Cf。端點鍵的格式檢查也沒涵蓋 Mn 的變體選擇符。
- 歸因:有證據的原有漏查。修前與修後的命令與結果如上,修補沒讓它更糟。

### F2 假名字能讓一行提醒少掉「提醒:」前綴,冒充「依假設成立」行
severity: minor
blocking: 否
引句:「`print(("格式錯:" + msg) if f["level"] == "error" else msg if (f["level"] == "note" or msg.startswith("依假設成立")) else "提醒:" + msg)`」
file: `scripts/lumos:50894`

- **攻擊路徑**
  - 誰:假設檔作者。
  - 從哪:`tables` 的表名。
  - 送什麼:表名寫成 `依假設成立`,來源 assumed,確認日期很舊。
  - 拿到什麼:`check` 文字輸出出現一行 `依假設成立:來源是假設或估算,…`,沒有「提醒:」前綴。這種行平常只有 budget 的超限判定才會有。
- **實測**:修前、修後都是這個輸出。
- **影響**:行內容是工具固定的句子,只有主詞是外來的,所以只是外觀冒充。
- 歸因:有證據的原有漏查。

## 三類檢視

① 提示注入

- 已看,有 F1、F2。
- **能擋住的**:端點鍵(`_pa_dirty`)與 budget 結果檔路由,控制碼、換行、方向控制、零寬、孤立代理字元、超過 120 字都被擋。ESC 與換行被換成空白,假「擋下:」換行行打不出來。三個 `--json` 出口都走 `_json_text_escaped`。
- **budget 路由**:帶 `\x1b]0;x\x07` 的結果檔列被略過。
- **輪廓 JSON**:外來文字只有 `method`、`route`,都由已驗證過的端點鍵拆出。

② 讀寫與執行越界

- 已看,無。
- **無寫檔、無外部程式**:新指令那一段沒有寫檔,也沒有 subprocess 或 shell。
- **讀檔回顯**:`--repo`、`--results` 指到任意檔案時,非 JSON 的檔只回「不是合法的 JSON」,不帶內容。我用內含 `SECRET_TOKEN` 的檔和 `/etc/passwd` 試過。
- **連結與 JSON 私密檔**:假設檔是指向 JSON 私密檔的連結時,只會印出不認得的鍵名(例如 `api_key`),不印值。
- **具名管道**:假設檔和結果檔是具名管道時,修前卡死(逾時 10 秒),修後回 2 並印「擋下:…不是一般檔案」,這項修復成立。
- **密鑰與信箱**:快照裡掃不到真密鑰或連線字串。信箱只有 `example.test`。
- **注入字串**:找不到注入字串。
- **方向覆寫字元**:快照裡只有測試檔兩處字面的 U+202E,是測試資料。

③ 非刻意守衛繞過

- 已看,無。
- **放行檔**:`.lumos/lint-waivers.json` 新增的四筆,指紋是「規則、檔名、命中那一行文字」的雜湊。我重算雜湊後,四筆各自只對到一行:
  - C901:`def _pa_validate(obj, today):`
  - C901:`def _pa_budget_cmd(root, results, as_json):`
  - DTZ011:`_pa_validate(v, _dt.date.today())`(`_pa_need` 內)
  - DTZ011:`F = _pa_validate(obj, _dt.date.today())`(`_pa_check_cmd` 內)
  - 這四行在 `scripts/lumos` 裡都只出現一次,沒有多放行。
- **anchor-baseline**:只改了 `scripts/test_lumos.py` 的雜湊,跟 `b2a99a6` 那版檔案的 SHA-256 一致。修前到修後的測試檔只刪兩行,就是 S37 那條期望,與簽章說明相符。

## 三問

- **原問題的修復效果**
  - ① 具名管道:修前卡住,修後回 2。
  - ② 端點鍵格式:修後帶標籤字元的 JSON 出口清乾淨,但變體選擇符沒被擋(見 F1)。
  - ③ 長清單效能與 ④ 自相關、⑤ 空檔提醒、⑥ 文件一致:屬別席範圍,未判定。
- **修補處的正常、錯誤與相鄰呼叫路徑**:一般檔案與連結讀取照常,用上面的實驗檔跑過。`_secinv_json_loads` 與 `_json_text_escaped` 不給新參數時,走原本的呼叫路徑。
- **新發現的同案例修前修後**:F1 和 F2 修前修後都存在,不是回歸。

## 圖譜鏡頭

所有固定席節點(`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`loop-convergence`、`pitfalls-code-loop` 等)都不受影響:
- 新指令那一段是獨立函式,沒碰 search、guard kill、bound-tests、re-inject 的程式。
- 共用函式只加了選用參數,預設行為不變。

## 看過的檔

**程式與測試**
- `scripts/lumos`
  - 新指令那一段,約第 50632 至 51060 行。
  - `_secinv_json_loads`、`_regular_own_fd`、`_read_fd_capped`、`_out_clean`、`_say_block`、`_json_text_escaped`、`_json_special_re`、`_lint_new_key`。
  - argparse 與 main 分派、HELP_WHEN。
- `scripts/test_lumos.py`:只看到跟錨簽章相關的差異。

**設定與基準**
- `.lumos/lint-waivers.json`
- `governance/anchor-baseline.json`

**技能與文件**
- `skills/`:3 檔,`csharp-idioms/SKILL.md`、`commands/04-自檢與健康.md`、`commands/INDEX.md`;另有 `reference.md`。
- `ARCHITECTURE.md`
- `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`、`docs/.kill-log.jsonl`
- `docs/lumos-toolchain-knowledge/Projects/`:3 檔(Macrobenchmark 退步提醒、效能假設檔直接取數與校正、效能假設檔與查詢預算)。
- `docs/lumos-toolchain-knowledge/Systems/`:5 檔(android-e2e-acceptance、csharp規則包、loop-retro、安全證據閘、效能假設檔)。

**卷證**
- `governance/replay/效能假設檔與查詢預算/verdict.json`
- `governance/review-reports/效能假設檔與查詢預算/`:共 106 檔,含 `evidence/` 底下各子目錄(exp2、exp2/raw、exp2/scripts、exp9、exp13、exp14、exp15、exp16、iface、raw、research、scripts)與 r1-* 檔。這一批只用 grep 掃密鑰、連線字串、信箱、控制字元、注入字串,沒採用結論。
- `governance/review-reports/code-效能假設檔第一階段/`:16 檔,只掃字串。

共 2 條,最高等級 minor。
