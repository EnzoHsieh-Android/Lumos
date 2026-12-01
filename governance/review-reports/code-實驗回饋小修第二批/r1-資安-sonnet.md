severity: minor

我補讀了 patch 裡 `.lumos/`、`docs/`(7 篇)、`governance/anchor-baseline.json`、`skills/` 底下 3 個手冊檔的全部變更行。其中計劃檔 `Projects/實驗回饋小修第二批_計劃.md`、三篇 Systems 筆記與 Verification 一篇是整段讀完。沒有 blocker 或 major。

**S1(推論,維持原判)**
severity: minor
blocking: 否
file: `scripts/lumos:36437`(`_vendored_state`,被新的 `_sc_judge` 沿用)
- 攻擊路徑:
  - 誰:陌生 repo 的作者。
  - 從哪:使用者打開那個 repo 後照常推送。
  - 送什麼:同一次改動新增 `scripts/hooks/<工具檔名>`,並附上自己填的指紋清單,內容是那支檔的雜湊。
  - 拿到什麼:小改動閘的裁判檔檢查不點名它。
- 為什麼只標推論:指紋清單是 repo 自己的檔,等於自己填帳本欄位,屬天花板內的刻意偽造。舊版 `_vendored_skip` 本來就信任同一份清單,這次沒有放寬信任面,而且這個豁免只動閘的判定,不執行檔案。
- 引句:「new_intact = _vendored_state(rr, end)[0] - (_vendored_state(rr, start)[1] if start else frozenset())」

**補讀各檔的結果**

1. **密鑰與信箱**:已看,無。
   - 新增內容只有公開網址(GitHub、Docker、OWASP 文件連結),沒有金鑰、token、信箱。
   - 檔案裡出現的 `@Config`、`@Ignore` 是 Kotlin 註記,不是信箱。

2. **手冊指令範例**(`05-設計審查迴圈.md`、`06-代碼審與推送.md`):已看,無。
   - `seat-check ... [--seat <席名>]` 的範例只教怎麼挑席。材料相對路徑先照目前目錄、再照派工單目錄,讀進來的內容只做引句比對,不印出,所以教不出越界外洩。
   - `lint-waive choice:<檔>:<行> --diff <A..B>` 要求附 `--note`(至少 10 個實字)。
   - 手冊有明寫 `--diff` 不跟 `--list`、`--ack`、`--all` 併用。
   - 手冊沒有教人設 `LUMOS_SKIP_*` 或別的環境變數,也沒有教人跳過閘。
   - 在主線上放行選擇點,是計劃明文要的功能(S8 條款),沒有一步繞過:放行檔記行指紋與範圍,事件多記 `diff` 欄,事後查得到。

3. **`.lumos/lint-waivers.json`**:已看,無。
   - 新增兩筆 C901 放行,`origin: ai`、`acked: false`。
   - 內容只是複雜度理由,沒有注入或越權。
   - 這兩筆沒被人確認過,屬既有流程,不是新洞。

4. **`governance/anchor-baseline.json`**:已看,無洞。
   - `scripts/test_lumos.py` 的雜湊與 `note` 更新,是依使用者無人值守授權代簽,備註裡有原話。
   - 這是既有的簽章流程。
   - 這份 patch 只能看到雜湊值有換,我沒有重算它是否對得上新的測試檔內容。

5. **計劃與 Systems 筆記**:已看,無。
   - 計劃檔〈天花板〉第 4 點與 `規格閘.md` 的「不選」都寫明:不整批豁免裁判檔,因為「同推一份改過的清單就放掉 hook」已被設計審打穿。這跟程式的只豁免新增且原封不動副本一致,S1 是同一條件下剩下的天花板內情況。
   - 〈依據來源〉的材料路徑兩層解法(目前目錄、再派工單目錄)沒有教人讀 repo 外的敏感檔。

6. **`Android測試防竄改檢查_計劃.md`、`選擇點表Android業務寫法_計劃.md`、Verification 筆記**:已看,無。
   - 只是條款文字、REVISIT 與上線日期的修改。

最嚴重 severity:minor;blocking 共 0 條

我沒有建臨時目錄,所以沒有東西需要清理。
