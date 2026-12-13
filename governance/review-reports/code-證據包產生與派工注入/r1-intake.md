# code-證據包產生與派工注入 r1 收貨紀錄

- 範圍:38be4609e86420e313722d6e60c15e69db58565b..51f9d242db929554addbaffae441afbae95e583f(凍結 r1-snapshot.patch,sha256 427834d4ab3769ef1f1ce9ea2d3d2791c5816725a3b940728764b6e2714b049d,2090 行)
- 拆包:r1-pkg-code.patch(1358 行,正確性/整合/資源/通才/架構對齊)、r1-pkg-tests.patch(732 行,邊界)、資安席拿整份。
- 派工前機械查:lint-new rc0、狀態 clean;pitfalls 清單 4331 筆 lint:ruff 是整支檔既有告警,只留 1 筆 pitfalls-builtin 給席位。
- 圖譜鏡頭:派工前已暖快取,但七席派工時鏡頭計算超時,固定席節點沒附上(各席回報「鏡頭計算超時」)。下一輪派工前一刻重暖、確認有附上。
- 中斷:會談程序中途結束,正確性、邊界、整合、資源、通才五席以續談接完同一份初讀(沒有新問題),工作目錄 `git status` 核過沒被動。
- 格式:正確性、邊界、資源三席結尾總結行寫成 `max severity:`,report-normalize 轉不了,退回該席只改那一行重交。
- 收貨四道:七份 report-normalize 通過、quote-check 全數錨定、refcheck 0 缺、seat-check 照派工單。

## 先查世界

- PRIOR-ART:讀檔防護共用(f1)——查 safe open/O_NOFOLLOW 逐段走路徑的做法:Snyk〈Safe Path Handling〉、git `open_nofollow`(沒有 O_NOFOLLOW 時退回 lstat 並回 ELOOP)、Rust path_jail 把逃出範圍/不存在/符號連結/權限分成不同錯誤。採用:把既有 `_spec_freeze_lstat` 拆成「回原因」的共用函式,spec-freeze 只看成敗、證據包讀端看原因,不另寫一套。來源 https://snyk.io/articles/safe-path-handling/ 、https://lore.kernel.org/git/YCvaRpQs99TBaCrQ@coredump.intra.peff.net/ 、https://docs.rs/crate/path_jail/0.4.0/source/src/open.rs
- PRIOR-ART:大小上限與非 ASCII(f8)——`ensure_ascii=True` 讓每個中文字變 6 位元組(OpenAI 社群量測);aisix 截斷時保留合法 JSON 並留 omitted_items 筆數;GitHub code scanning 超過上限只留優先度高的。採用:照位元組量,其他來源刪光仍超過時密鑰也從尾端刪並在狀態列記另有 N 筆(寧可少列、不可整份寫不出)。來源 https://community.openai.com/t/server-side-issue-high-token-cost-for-non-latin-characters-in-structured-output-descriptions/1332585 、https://github.com/api7/aisix/pull/747 、https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/troubleshoot-sarif-uploads/results-exceed-limit
- PRIOR-ART:測試缺口(f2–f7、f11)——存活的比較變異指出缺的界線值,在那個值寫測試即可殺掉(muttest 說明、Google〈Practical Mutation Testing at Scale〉每行一個變異當測試目標)。採用:每個被點名的守衛在界線值與每一類各補案例,補完逐一改壞確認會紅。來源 https://ftp.fau.de/cran/web/packages/muttest/vignettes/interpreting-results.html 、https://arxiv.org/pdf/2102.11378
- f9、f12、f13(失敗代碼與原因字樣)、f10、f14、f15(文件接線):照專案既有失敗代碼表與筆記寫法,查無需外部做法,不另查。

## 重現表

| id | 來源 | 重現 | 結果 |
|---|---|---|---|
| f1 | 架構對齊 | 開檔對照 `_spec_freeze_lstat` 與 `_lens_evidence_load`:逐段 lstat、S_ISREG、resolve().relative_to 三步重寫一份,路徑段檢查另寫一份 | HIT |
| f2 | 邊界 F1 | 副本改壞 base 不核對、`..`/`.git` 放行後跑 `-k t_lens_evidence_pack_missing_note` → 25 passed, 0 failed | HIT |
| f3 | 邊界 F2 | 副本把 oversize 筆數改成 0 後跑 `-k t_evidence_pack_lint_not_checked` → 7 passed, 0 failed | HIT |
| f4 | 邊界 F3 | 讀測試:`check("S7 五種情況都沒有寫成有檢查", True, "")` 第二參數是字面 True | HIT |
| f5 | 邊界 F4 | 席位改壞重現(S15 `>`→`>=` 8 passed);編排者讀測試確認無 pitfalls-stack 條目、無 2000/2001、50/51 案例 | 採信 |
| f6 | 邊界 F5 | 席位改壞重現(pitfalls 列改 checked 後 S9 4 passed);讀碼確認四條設定警告分支無案例 | 採信 |
| f7 | 邊界 F6 | 席位實測 92.3 秒、執行器標餘裕不足 3 倍 | 採信 |
| f8 | 正確性 1、資源 1 | 兩席各自直接呼叫 `_evidence_pack_build` 得 ValueError(2000 筆中文檔名),ASCII 對照 369158 位元組 | 採信(兩席獨立一致) |
| f9 | 正確性 2 | 讀 `_evidence_lint_unran_status` 末行:非早退狀態一律落 no-files | HIT |
| f10 | 整合 1 | grep `evidence-pack` 於 skills/ 與 commands/ 為 0 筆 | HIT |
| f11 | 資源 2 | 讀 `t_evidence_pack_sigterm_reaps`:只送 SIGTERM | HIT |
| f12 | 通才 1 | 讀 `_evidence_pack_range`:範圍格式錯回 git_failed | HIT |
| f13 | 通才 2 | 讀 `_lint_new_tools`:放行的告警在 `new` 被扣掉,證據包沒帶 waived 筆數 | HIT |
| f14 | 資安 F1 | 推論:同 lint-new 既有行為,證據包多一個入口 | 採信(文件折入) |
| f15 | 資安 F2 | 推論:跟 LUMOS-IMPACT/LUMOS-SPEC 同慣例,仍要 sha 與範圍兩端對上 | 採信(文件折入) |

## 發現與去向

- f1 major:讀檔防護抽共用函式,證據包讀端與 spec-freeze 都改叫它 → 折入(code)
- f2 major:S14 補 base 單邊不同、`..`、`.git`、剛好 1 MB 可讀、1 MB+1 拒、`[]` 回 bad_json → 折入(code)
- f3 major:S7 每一類部分沒檢查(env、budget、too-long、report_only、sep_emptied、oversize、uncovered)各一案例,斷言分類而非「1 條」 → 折入(code)
- f4 minor:拿掉恆真斷言,補 unran 狀態兩支 → 折入(code)
- f5 minor:S5 補 pitfalls 先於 pitfalls-stack 刪、2000/2001 筆密鑰;S15 補 50/51 → 折入(code)
- f6 minor:S9 補 pitfalls 失敗記沒檢查;S19 補四條設定警告分支 → 折入(code)
- f7 minor:縮減 S14/S8 測試成本 → 折入(code)
- f8 minor:照位元組量、密鑰最後也可從尾端刪並記筆數,計劃 S5 與預期值表同步改 → 折入(code)
- f9 minor:沒跑到的原因照實際狀態附 → 折入(code)
- f10 minor:code-loop skill、commands/06 補「凍結材料時跑 evidence-pack、派工詞貼 LUMOS-EVIDENCE」 → 折入(spec)
- f11 minor:中斷測試補 SIGINT、SIGHUP → 折入(code)
- f12 minor:範圍格式錯另立失敗代碼 → 折入(code)
- f13 minor:來源狀態列帶放行筆數 → 折入(code)
- f14 minor:Systems/證據包 註明會執行專案宣告的檢查命令(同 lint-new) → 折入(spec)
- f15 minor:Systems/codex-harness 註明取第一條標記行、仍要 sha 與範圍兩端對上 → 折入(spec)
