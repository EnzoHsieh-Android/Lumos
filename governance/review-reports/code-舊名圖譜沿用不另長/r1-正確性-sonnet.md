severity: minor

四種佈局加上新舊名並存、repo 目錄叫 `knowledge` 的情況,我都實際跑過,沒找到會做出錯行為或損壞資料的洞。只有一條輸出字樣上的小問題。

## F1 舊名佈局的 update 印出 `slug=` 後面是空的
severity: minor
blocking: no
引句:「    slug = _slug_of_vault(vault)   # 舊名 docs/knowledge 回空字串;原本回 knowledge,拼成 docs/knowledge-knowledge 另長一個圖譜」
佐證: `scripts/lumos:38284`(`print(f"lumos update — 來源 {src} → 本專案 {root}（slug={slug}）")`,這行不在 diff 內,由 diff 帶進來的空字串 slug 直接餵給它)

- **失敗場景:** 舊名 `docs/knowledge` 專案跑 `lumos update --no-pull`,slug 是空字串,第一行會印成 `（slug=）`。
- **影響:** 只影響人讀的訊息,檔案與路徑都對。diff 只改了 `_vault_rel` 一處的空字串約定,漏了這個印字樣的地方。
- **重現:**
  - 指令:在只有 `docs/knowledge` 的臨時 repo 跑 `lumos update --no-pull`。
  - 輸出:`lumos update — 來源 … → 本專案 …/legacy（slug=）`

## 逐項核對(其餘不成立,未列為 finding)

- **空字串 slug 有沒有被當成「沒給」:**
  - 它只流進 `_expected_claude_body` / `_vault_rel` / `_scaffold_project`(用 `slug or kg.name` 處理)、`_reinject_all`(含 Codex 指示檔)、`_vendor_toolchain`、`_update_rule_plan`、`_update_preview`。這些地方都沒有 `if slug` 或 `slug or` 的分支。
  - 實測 CLAUDE.md 與 AGENTS.md 的區塊都寫成 `docs/knowledge/`,doctor Check D 兩者都判一致。
  - 其他 `slug` 比對點(`lumos:69251`、`lumos:70142` 附近)用的是另一組 `_vault_slug_of`,不吃這個空字串。
- **有沒有漏改的 `docs/{slug}-knowledge`:** grep 全檔後,拼圖譜路徑的地方只剩 `_vault_rel` 一處。
- **新舊名並存:**
  - `_vault_in` 把 `*-knowledge` 排在 `docs/knowledge` 前面,init、update、doctor 全選 `foo-knowledge`。
  - 三處取的是同一個,沒有彼此打架。`docs/knowledge` 不會被碰,也不會再長新資料夾。
- **舊版工具讀新佈局:** 舊 `lumos doctor` 對新寫出的 `docs/knowledge/` 區塊會報漂移,因為它把 slug 算成 `knowledge`。這是原缺陷本身,不是這次造成的。專案裡 vendored 的舊工具要 `update` 一次才會好。
- **冪等:** 每個佈局都跑 init 再 update 再 doctor,`docs/` 底下沒有新增資料夾,doctor 沒報漂移。
- **未改的既有行為(不算這次的錯):** 獨立圖譜 repo(根目錄有 `MOC/`、`Systems/`)的 `init --force` 仍會建出 `docs/core-rules-knowledge`,之後 `_vault_in` 會選它,`update` 也是 `vault.parent.parent`。這跟修前行為相同,筆記也已承認是範圍外。
- **`--name knowledge` 蓋掉舊名圖譜:** 在有舊名 `docs/knowledge` 的 repo 顯式給 `--name knowledge` 會建出 `docs/knowledge-knowledge`。之後 `_vault_in` 優先選它,`show a` 讀不到舊筆記。這是使用者自己下的指令,修前行為也一樣,所以不報。
- **測試:**
  - `python3.14 scripts/test_lumos.py -k legacy_docs_knowledge` 得到 11 passed。
  - 判準獨立:斷言看的是 `docs/` 底下有沒有多出 `*-knowledge`、CLAUDE.md 內容、doctor 輸出、`show a` 的內文,不是把實作重寫一遍。
  - 對 `_slug_of_vault` 的獨立圖譜分支有對照組(`got == ["core-rules"]`),能擋住 `existing != root` 被拿掉。
  - 我沒有自己做變異驗證,筆記寫的六個變異我沒有重跑。
  - 沒測到的是 `update --dry-run` 走空字串 slug 的路徑。我手動跑過 `update --dry-run`,結果正常,不算缺口。

## 圖譜固定席
派工單說這次沒附固定席節點(鏡頭計算超時),所以沒有節點可逐條判。我只讀了 diff 內三篇筆記:
- Issues 那篇的 `[test:t_wire_suggestion_keeps_legacy_docs_knowledge_vault]` 指到實際存在且通過的測試。
- `lumos-cli-lifecycle` 的 WHY 行寫「空字串 slug 是約定」,跟程式一致。
- `bootstrap一鍵對稱_計劃` 說獨立圖譜那半照舊,實測也是照舊,所以這份 diff 沒有破壞任何宣稱的合約。

## 四種佈局實跑結果
我在臨時 repo 和臨時來源下實跑。每個佈局都跑 `init --force --no-pull`,再跑 `update --no-pull`,最後跑 `doctor`。

| 佈局 | `docs/` 底下結果 | 區塊與 doctor |
|---|---|---|
| ① 舊名 `docs/knowledge` | 只有 `knowledge`,沒長新資料夾 | CLAUDE.md 寫 `docs/knowledge/`,doctor Check D 一致 |
| ②′ `docs/foo-knowledge` | 只有 `foo-knowledge` | `docs/foo-knowledge/`,一致 |
| ③ `docs/knowledge-knowledge` | 只有 `knowledge-knowledge`,slug=knowledge | `docs/knowledge-knowledge/`,一致 |
| ④ 獨立圖譜 repo(`Core_Rules`) | 建出 `docs/core-rules-knowledge`,與修前行為相同 | 一致 |
| 新舊名並存 | 兩個都在,沒新增 | init、update、doctor 都選 `foo-knowledge` |
| repo 目錄就叫 `knowledge` + 舊名佈局 | 只有 `knowledge` | 一致,`update --dry-run` 正常 |

我造的臨時目錄已用字面指令刪除。

最後總結:minor
