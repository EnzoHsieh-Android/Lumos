severity: clean

架構對齊審查沒有找到不一致,沒有 finding 條目。比對範圍是審材裡的人看部分,加上 `suite_split.py` 的檔頭、入口的載入器,以及 142 個分檔的檔頭和簽章檔。我沒有逐位元組重驗搬移內容,也沒有跑任何測試。

## 第一問:分層與依賴方向 — 對齊

- **載入方向**:入口 `_load_suite_parts` 依檔名排序,在自己的命名空間執行分檔;分檔不 import,直接用入口的共用函式。對照 file: `scripts/test_lumos.py:992-1022`。
- **放置位置**:測試放 `scripts/lumos_tests/`,入口只留共用函式、執行器與載入器,跟手冊〈新測試放哪〉一致。
- **產品端**:第二個提交沒有改 `scripts/lumos`。單檔包由既有的 `_suite_bundle` 組(file: `scripts/lumos:45572-45592`),沒有新增跨層呼叫。
- **每支檔有家**:142 個分檔沒列進任何節點的 `about_code`。`_nodehome_is_test` 會依 `test_` 開頭的檔名把它們當測試檔略過(file: `scripts/lumos:65888-65911`),跟 `scripts/test_*.py` 走同一條規則,計劃〈拆測試總檔_計劃〉第 131 行也寫明了。

## 第二問:命名與錯誤處理 — 對齊

- **分檔檔頭**:我程式比對了 142 個分檔的前 6 行,把主題名代換掉之後完全相同,都帶 SPDX 兩行。
- **簽章檔**:142 份都是 `file`、`sha256`、`approved_at`、`note` 四個鍵,跟既有的 `governance/anchors/scripts/test_lumos.py.json` 同形,雜湊值與現檔全部相符。
- **帳本**:簽章帳是 `docs/.ledger/governance/` 底下一個新的分段檔,`gate` 為 `anchor-approve`,沿用既有做法。
- **錯誤處理與日誌**:這兩個提交沒有新增任何錯誤處理或日誌路徑。

## 第三問:有沒有第二種做法 — 對齊

- **`# ruff: noqa: F821`**:repo 裡沒有 ruff 設定檔(沒有 `ruff.toml` 或 `pyproject.toml`)。既有的抑制都寫在原始碼裡,例如 file: `scripts/lumos:51738` 與 `scripts/lumos:71118` 的行內 `# noqa: E731`。這次是同一套機制的檔級寫法,只關一種告警,理由寫在產生它的 file: `scripts/suite_split.py:34` 和手冊裡,不算另起一套。
- **計數標記**:`Systems/check-y-symbol-existence` 只改了 `lumos:count` 的 `in=` 路徑,沿用原機制。`t_checky_` 在新路徑的分檔裡是 10 支,全部分檔合計也是 10 支。
- **手冊新增的一句**(新主題分檔要自己加 noqa 行),跟切檔程式產的檔頭一致。

派工詞沒有附表態記錄,所以沒有張力欄位要查。

不對齊共 0 條,其中 major 0 條。

## 固定席

- **測試分檔工具〔家〕**:檔頭改動在筆記裡有對應的 WHY 行,也寫了否決方案與代價;`t_tsplit_split_and_verify` 加了對應斷言。對齊。
- **測試假綠形態〔家,合約〕**:合約要求翻紅釘配前置斷言。這次是搬移加一條檔頭斷言,沒有新的 bug 修法翻紅釘;搬移後斷言是否原樣,由搬移比對那幾席判,我沒重驗。
- **測試執行器〔家〕**:載入方式、`-k` 的用法、分檔命名都跟入口現行載入器一致。
- **arch-alignment-lens〔家〕**:它列 `scripts/test_lumos.py` 為自家檔,入口仍在原路徑;這次沒有動本鏡頭的行為。
- **授權與歸屬〔家,合約〕**:142 個分檔都有 SPDX 行;審材沒有改白名單或刪檔邏輯,授權檔沒有進 `_VENDORED_TOOLKIT` 的途徑。授權相關測試我沒跑。
- **test-quality-handbook〔家〕**:⚠ 交編排者(屬筆記現況,不是架構不一致)。該節點第 64 行的 WHY 仍說摘要裡的 `[test:]` 綁到 `scripts/test_lumos.py`「這支檔裡的個別測試」;搬移後個別測試在分檔,入口已經沒有測試。
- **bound-tests-gate〔合約〕**:`.lumos/config.json` 的 `run_cmd` 仍是 `scripts/test_lumos.py -k {method}`,入口路徑沒變。合約測試我沒跑。
- **canary-audit〔合約〕**:兩條合約綁的測試屬於被搬移的測試,審材沒有改 canary 的產品碼;是否逐字搬到分檔,由搬移比對判定。
- **只列名的節點**(guard-kill、lumos-cli-lifecycle、slim 三篇、lumos-cli-read、design-loop、節點範圍與索引守衛、cochange-guard、check-r-guard,以及列名的各計劃):這次沒有改 `scripts/lumos`,從分層與做法一致性看沒有牽動。這些節點我沒有逐篇打開。

我沒有建立任何臨時目錄或 repo,所以沒有東西要刪;repo 內沒有改任何檔。
