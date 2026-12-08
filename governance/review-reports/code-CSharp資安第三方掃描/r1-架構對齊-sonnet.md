severity: major

三問都以 diff 為準,對照既有檔。重現與引句都附在各條。

## 1. 分層與放置

**對齊。**
- 本體 `skills/csharp-idioms/SKILL.md` 加一段「參考檔」指路,長的做法搬到同資料夾的 `skills/csharp-idioms/security-scans.md`。這跟 Kotlin 的做法同形:`skills/kotlin-idioms/SKILL.md:8` 指到 `checks-catalog.md` 與 `test-templates.md`。
- 其他三個棧(java、node、python)只有單一 `SKILL.md`,沒有可比的參考檔,不算分岔。
- 新增的 `skills/csharp-idioms/security-scans.md` 沒有重寫資安護欄手冊的登記步驟與欄位。`skills/lumos-project-notes/commands/10-資安護欄.md` 只寫到 `sarif` 與 `calibration_representative` 的原則。`osv_packages`、`vulndb_fetched_at` 這類欄位,手冊本來就沒有。文件跟手冊沒有出現兩種說法。
- 本體的三節(相依掃描、秘密掃描、CodeQL)只留 4 行以內的指路。〈個資與外洩〉留在本體。這個放置符合計劃的裁定。

## 2. 命名與寫法

**大致對齊,有一處小不一致(a2)。**
- 測試的寫法沿用既有的 `t_csharp_idioms_*` 命名、`[S<n>]` 條款標記,以及 `check("★前置★ …")` 這個前置檢查慣例。
- 取節與取圍欄沿用既有的 `_cssec_md_section` 和 `_kt_fence_blocks`,沒有另寫。
- `_csperf_skill_text`、`_csperf_skill_section`、`_csperf_fences` 是在既有的 `_csperf_skill_section` 上收斂出來的薄封裝,不是另一套。

## 3. 第二種做法

**有一條不對齊(a1)。**

### a1 測試自寫圍欄剝除,用了專案明令禁止的成對正則
severity: major
blocking: 是
引句:「prose = re.sub(r"(?ms)^```.*?^```[ \t]*$", "", (root / "skills/csharp-idioms" / fn).read_text(encoding="utf-8"))」
file: `scripts/lumos:364`、`scripts/lumos:5408`。`scripts/test_lumos.py` 裡的 `m` 是已載入的 lumos 模組,`m._strip_fences_text` 可以直接用。
- 專案在 `scripts/lumos:364` 明寫「FENCE_RE 已於 2026-08-03 移除,不要再加回來」。理由是它假設圍欄成對、收尾標記在第 0 欄。專案規定改用 `_visible_lines`,要保留 inline code 就用 `_strip_fences_text`。
- 新測試正是用 `(?ms)^```.*?^```` 手寫了一次。這是「文件裡抽程式碼區塊」的第二種做法,而且是被禁的那種。
- 失敗場景:技能檔某個圍欄的收尾縮排了兩格(`  ```​`)。成對正則會錯配,把後面的真散文整段吞掉,連結檢查就看不到壞的 `[[連結]]`。
- 重現:
  - 輸入:`"a\n```toml\n[[x]]\n  ```\n[[壞連結]]\n```bash\nls\n```\n"`
  - 新測試的正則取出的連結:`[]`(漏掉壞連結)
  - `m._strip_fences_text` 取出的連結:`['壞連結']`
- 修法:改呼叫 `m._strip_fences_text(text)`。圍欄裡的 TOML `[[...]]` 照樣被剝掉,原本的目的不變。

### a2 技能檔的新節沒有編號,跟既有的 R 編號、效能證據節的做法不同
severity: minor
blocking: 否
引句:「### 套件弱點稽核:正向對照、排查與選用寫法」
file: `skills/csharp-idioms/SKILL.md:27`(`### R1.` 起一路編到 R12)、`skills/csharp-idioms/SKILL.md:300`(〈效能證據怎麼留〉節也沒有編號)
- 只有「一、並行…四、LINQ」那四組規則有 R 編號。
- 同檔後面的配方節(`### 資安分析器配方`、`### 套件弱點稽核`)與〈效能證據怎麼留〉都沒有編號。新增的各節跟這些無編號配方節一致,只是跟 Kotlin 的 R 編號風格不同。
- 結構沒有分岔,跟自己檔內的鄰居是對齊的,只是跟其他棧不同。所以降為 minor,可以不處理。

不對齊共 2 條,其中 major 1 條。
