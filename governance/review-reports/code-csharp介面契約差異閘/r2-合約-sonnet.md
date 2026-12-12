severity: minor

第 2 輪我只找到一條小問題。本輪修補的行為都有測試守著,我另外改壞程式驗過。沒有發現修復造成的回歸。

### C1 兩版都不是 OpenAPI 3 時「用誰的原因句」沒有測試鎖定
severity: minor
blocking: 否

引句:「    wb, wt = _cd_is_oas3(rb), _cd_is_oas3(rt)」

- **現況**:`_cd_oas3_why` 在兩版都不是 OpenAPI 3 時回 `wb or wt`,即基準那一版的原因。這延續修前 `_cd_is_oas3(rb) or _cd_is_oas3(rt)` 的順序,docstring 也寫「基準那一版也不是時用基準那一版的」。
- **改壞(M3)**:我在臨時複本把 `return wb or wt` 換成 `return wt or wb`,`-k contract_diff_upgrade` 仍是 8 passed, 0 failed。
- **為什麼測試抓不到**:測試的「兩版都是 Swagger 2.0」案例兩邊原因句相同。
- **具體場景**:基準是非 UTF-8、被推那版是 Swagger 2.0 時,訊息會從「這支文件不是 UTF-8 編碼……」變成「不是 OpenAPI 3 文件(……)」。
- **影響**:只改措辭,不改判定,所以只算 minor。
- 歸因:未判定。修前沒有這條順序的測試,這是修補新增分支的覆蓋缺口,不是行為回歸。我沒有對修前版本跑同一案例。

### 已驗主張與證據

**修補三問(第 24 行)**
- **①原問題的修復效果**
  - Tab 註解:在臨時複本把正規式改回 `" #"`,`t_contract_diff_yaml_tab_comment` 紅。
  - 記憶體上限:把 `"breaking", limit, env_edit, rss=True` 改成 `rss=False`,`t_contract_diff_tool_memory_cap` 紅(2 條斷言)。
  - 升級那次推送的原因句:
    - M1,把 `if ctx.get("push"):` 改成 `if False:`,`t_contract_diff_upgrade_push_hint` 紅(3 條斷言)。
    - M2,不分上游,同一測試紅(5 條斷言)。
  - 登記與型錄節序:`t_contract_diff_registered`、`t_csharp_security_catalog_covers_rules`、`t_command_index_complete` 在修後都綠。
- **②正常、錯誤與相鄰路徑**
  - `-k contract_diff` 共 337 passed, 0 failed,帶 oasdiff 的真工具測試也在內。
  - 被推那版不是 OpenAPI 3、兩版都不是、手動 `--diff` 起點不是,這三個對照案例都維持原句,沒有被升級那次推送的新句蓋掉。
  - `openapi: 3.0.0#x` 這種前面沒有空白的 `#` 行為不變。
- **③同一案例修前、修後**:修前版本我沒跑,見上面的歸因。

**修補鏡頭歸因與 preserve**
- `r2-behavior-cases.md` 的 repair 與 preserve 各案例都已核對。
- 例外是基準與被推兩版原因句不同的組合,preserve 沒有案例,即 C1。

**④程式印的訊息照貼**
- 在臨時 repo 用真 oasdiff 刪掉一個端點,擋下訊息印出放行指令。
- 我整行照貼並補上 `--note`,放行成功,再比一次回「乾淨」、離開碼 0。
- 筆記寫的「單次略過是 `LUMOS_SKIP_CONTRACT_DIFF=1 git push`」與程式一致:`_cd_say_skip_env` 直接放行並記帳,沒有互動確認。

**⑤數字對得上**
- `lumos --help` 的頂層指令數是 108,與 `ARCHITECTURE.md:108`、`ARCHITECTURE.md:112`、`ARCHITECTURE.md:142` 和 `skills/lumos-project-notes/reference.md:120`、`skills/lumos-project-notes/reference.md:1267` 一致。
- `scripts/hooks/pre-push:90` 的「12 道閘裡的 11 支」與 `scripts/hooks/pre-push:119` 的「12 道閘」,跟列舉的中斷清單一致。

**技能文件採用步驟**
- `skills/csharp-idioms/checks-catalog.md:208` 起的〈介面契約差異閘〉:設定鍵 `gate`、`specs`、`budget_sec` 與副檔名,都跟程式接受的一致。
- 新節排在〈告警型錄〉之前,〈資安涵蓋〉仍是最後一節。
- 「剛升級的那次推送改用單次略過、合進主線後比得到」與程式一致:`_cd_base` 在推送模式下基準是主線分岔點。

**pitfalls 鏡頭**
- 命中 4 筆 pitfalls-builtin,全是「檔案 handle 有沒有 with 或 close」:`scripts/lumos:62685`、`scripts/lumos:62785`、`scripts/lumos:62787`、`scripts/lumos:62816`。
- 四處都已用 `with open(...)`,判誤報。
- 另有 4411 筆 `lint:ruff`,是整支檔的既有積欠,不在本次改動範圍。

**圖譜鏡頭**
- 尾端沒附固定席節點,不需逐條答。
- 本席對 `Systems/contract-diff.md` 與 `Systems/csharp規則包.md` 的修補差異只做了字面核對,兩邊都沒有與程式矛盾的說法。
- 一處精度問題:技能文件的已知限制寫「印一句『沒有基準、不比』就放行」,漏了「新分支」這個前提。
  - 程式實際的訊息是「沒有基準(遠端沒有可比的主線、這條是新的 ref)」。
  - 程式只在 `_ZERO_SHA_RE.fullmatch(a)`(遠端舊值全零)時走這條。
  - 筆記有寫「新分支」,技能文件沒寫;措辭層級,不列為 finding。

**未驗範圍**
- 沒跑不帶 `-k` 的全套。
- 沒在真的 `git push` 流程裡跑掛鉤,只跑了 `contract-diff --diff` 與既有掛鉤測試。
- `ci.yml` 的 oasdiff 安裝步驟不在本席審查範圍,沒審。
- 沒帶任何 `LUMOS_SKIP_*` 實跑。
- 臨時目錄與我自己留下的紅燈暫存現場都已刪除。

最高等級:minor
