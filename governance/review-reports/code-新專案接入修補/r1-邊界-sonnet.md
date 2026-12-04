severity: major

1. 「舊的空殼節點多掛一支檔」的提醒被拿掉,現有測試照綠
severity: major
blocking: 否
引句:「if route_src.get(rel, rel) not in B.notes and _nodehome_is_skeleton(note["text"]):」
file: `scripts/lumos:52538-52560`(`_nodehome_evaluate` 的 [S15] 段;修補的 `+` 行在 diff 的 r1-snapshot.patch 約第 797 行)
- 修補自己宣稱「只豁免這次才新建的空殼」,「舊節點多掛一支沒提到照唸」。
- 實際行為:`lumos new system Alpha --code a.sh` 建的空殼節點先提交,之後 about_code 再加 `b.sh` 並暫存。原版 `lumos home check --staged` 印「Systems/Alpha 這次多管了 b.sh,可是它的摘要和正文連這個檔名都沒提到」。
- 重現:我在 clone 裡把判斷改成 `if _nodehome_is_skeleton(note["text"]):`,拿掉「這次才新建」的條件,同樣情境完全不出聲。
- 改壞後 `python3.14 scripts/test_lumos.py -k newsys` 結果是 8 passed, 0 failed,`-k nodehome_new` 是 16 passed, 0 failed。
- 原因:新增兩支測試的「舊節點」對照組都是有正文的節點(`_nh_node(... body="實作在 `src/a.py`。")`)。沒有任何一支測「舊的、仍是空殼的節點多掛檔」。
- 這是提醒不擋,但「新建」條件是這個修補的另一半,沒有測試保護。
- 我另跑了 `-k home`,逾時前沒出結果,已中止,所以不確定全套是否有別支會紅。

2. 「只建圖譜」的中間態,install 與 enforcement 都叫人跑 `lumos init`,但 init 什麼都不做
severity: minor
blocking: 否
引句:「return _vault_in(root) is None or not (root / "scripts" / "lumos").is_file()」
file: `scripts/lumos:36553-36556`(`_project_unwired`),受影響的輸出在 `scripts/lumos:41763-41768` 與 `scripts/lumos:39399-39403`
- 重現:新 git repo 跑 `lumos init --no-hooks`(文件寫明「只建圖譜輕量版」),之後在專案根:
  - `lumos install` 結尾印「⚠ 這個專案還沒接上(…)… lumos init」。
  - `lumos enforcement` 結尾印「這個專案還沒接上 lumos(沒有圖譜或 CLAUDE.md,專案掛鉤也沒裝)→ … lumos init」。
  - 照做 `lumos init`,只印「✓ 此 repo 已有 vault: docs/p2-knowledge」和「要在既有 vault 上重裝/更新 hooks 與工具組用 --force」,什麼都沒裝。
- 原因:`_project_unwired` 的「沒有 scripts/lumos」會把這個狀態判成沒接上,但 `cmd_init` 在 `existing is not None and not force` 時直接早退。
- 這個狀態正是 `t_install_hints_init_in_uninit_repo` 的 `half` 案例,測試把它釘成「應該提示 init」。
- enforcement 的文字「沒有圖譜或 CLAUDE.md」在這個狀態下也不符,圖譜明明在。
- 應該建議 `lumos init --force`,或把這個狀態分開處理。

以下面向我實際跑過,沒有問題:
- 新 git repo `lumos install` 會印 init 提示;沒接上的專案 `enforcement` 會改建議 init。
- 第一次 init 印「裝入工具檔 34 支」;同一專案再 `init --force` 印「工具檔都跟來源一致」。
- `new system --code gradlew` 建好後直接提交不被唸。
- `anchor approve`:消費專案 14 個錨點,不再提 `test_autonomous_loop.py`。
- 消費專案自己放一支同名檔,approve 後不入基準線,這符合修補的設計。
- `*.gradle.kts` 計數:`Build.Gradle.KTS`、`settings.gradle.kts`、`sub/foo.gradle.kts` 都被跳過;`gradle.kts` 本名與 `x.kts` 照算。
- 專案只有 `.gradle.kts` 時技術棧推測落空,doctor 的 S3 仍唸那三支檔,與修補無關。
- `lint-new --diff` 沒宣告時印 no-config 加新句、rc 0;`--json` 時 JSON 仍是最後一行。
- 唯一的小問題:`.lumos/lint.json` 存在但內容是 `{}` 時,沿用的舊 reason 字串仍寫「都不在」,這不是這次新增的。

固定席節點判斷:
- lumos-cli-lifecycle 的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間):不影響。diff 沒碰 `_reinject_*`,`_vendor_toolchain` 只改複製迴圈和說明訊息。
- anchor-integrity、bound-tests-gate、guard-kill、design-loop、lumos-cli-read:不影響。
- 錨點清單只在 `cmd_anchor_approve` 縮小,`anchor verify` 讀 baseline,不受影響。
- pitfalls-code-loop:`lint-new` 只多印一句,退出碼對照表未動。
- manifest 的 py-* 表態:我同意 na,diff 沒有新的非同步、外呼或快取。
- 本次沒有「這次新增的殘留」段,殘留問答不適用。

severity 總結:major
