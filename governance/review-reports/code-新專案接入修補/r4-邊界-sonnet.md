severity: minor

1. bootstrap 與 install 提示取 git 根時,用 `rstrip("\n")` 會連目錄名自己的結尾換行一起吃掉,已接上的專案被判成沒接上。
severity: minor
blocking: 否
引句:「root = Path(top.stdout.rstrip("\n"))   # 只去結尾換行:目錄名本身可以以空白結尾」
file: `scripts/lumos:36576`(`_install_project_hint`)。bootstrap 同一寫法在 `scripts/lumos:39368` 一帶,`.rstrip("\n"))` 結尾那行。
失敗場景:
- `git rev-parse --show-toplevel` 對名為 `proj\n` 的目錄印出 `…/proj\n\n`。`rstrip("\n")` 吃掉兩個換行,路徑變成 `…/proj`,指到不存在的位置。
- 作者要修的是目錄名以空白結尾,測試也只造了 `"wired "`,沒造結尾換行的名字。
- 重現指令:建 `nl/proj⏎`(目錄名最後一個字元是換行),裡面放 `docs/w-knowledge/Systems/`、`scripts/lumos`、`CLAUDE.md`,`git init`。在該目錄跑 `lumos install --force`,再跑 `lumos bootstrap --lumos-home <來源>`。
- 修後輸出一:`⚠ 這個專案還沒接上(…/nl/proj,沒有圖譜):… lumos init`。
- 修後輸出二:`[3/3] 非互動環境,跳過建專案`,沒有走 `裝 repo hooks`。
- 對照:目錄名結尾是空白(`"sp "`)的已接上專案,修後走 `[3/3] 裝 repo hooks（…/nl/sp ）…`,這部分修好了。
- 正解是只去掉一個結尾換行,例如 `removesuffix("\n")`。
歸因:有證據的原有漏查。修前 d7e02266 的 install 提示用 `.strip()`,bootstrap 也用 `.strip()`,結尾換行目錄名同樣失敗。修後只修好「空白結尾」,換行結尾沒改善也沒更糟。

2. 接上判準只看 `scripts/lumos` 與 `CLAUDE.md`。專案缺 `scripts/hooks/pre-commit`、`pre-push` 時,bootstrap 印成功,enforcement 叫人跑修不好的指令。
severity: minor
blocking: 否
引句:「lack = [n for n, ok in (("沒有工具檔 scripts/lumos", (root / "scripts" / "lumos").is_file()),」
file: `scripts/lumos:36553`(`_project_wire_cmd`)
失敗場景:
- 有 `docs/knowledge/`、`scripts/lumos`、`CLAUDE.md`,但沒有 `scripts/hooks/` 與 `merge-claude-settings.py` 的專案(損壞或半裝的狀態)。
- 修前 `lumos bootstrap --lumos-home <來源>`:`有 vault(knowledge)但無 vendored 工具——跑 lumos init --force 補齊(不自動動)`。
- 修後同一現場:`[3/3] 裝 repo hooks（…/dk）…  ✓ hooks:core.hooksPath 已設`,rc0。
- 實際上 `core.hooksPath=scripts/hooks` 指向不存在的目錄,兩道閘都是空的。
- 同一現場的 `lumos enforcement` 在修前、修後都顯示 `git-pre-commit inactive … pre-commit 缺`,建議 `lumos install --force`。`_project_wire_cmd` 回 `(None, "")`,所以不改建議,而那一句修不了專案層。
- 這個判準讓「損壞的半裝專案」從被叫去補齊,變成靜默放行。
- 測試只造過缺 `CLAUDE.md` 與缺 `scripts/lumos` 兩種,沒有缺 hooks 的案例。
歸因:bootstrap 那條是有證據的修復回歸。修前用 `merge-claude-settings.py` 當標記,這個現場會被叫去補齊;修後改判準就放行了。enforcement 建議 `install --force` 是有證據的原有漏查,修前同樣。

未驗範圍:
- `lint-new --worktree` 路徑(`scripts/lumos:44630`)的 `no-config` 分支沒有印新加的那句,只在 `--diff` 路徑有。我沒造出能走到 worktree `no-config` 的現場(實跑落到 `not-checked`),所以不列 finding。
- slim 安裝的專案(只有 CLAUDE.md、沒有圖譜與工具檔):提示與 enforcement 會建議 `lumos init`,那等於從精簡版升到完整版,是否合設計我沒判。
- docs/ 讀不了時,enforcement 在修前、修後都有 traceback,是原有問題,不在本輪範圍。
- `--lumos-home` 還不存在要 clone 的路徑,我只讀了程式,沒有實跑。

三問:
- ① 原問題的修復效果,各有同一案例的行為證據:
  - 舊消費專案(有 `merge-claude-settings.py` 與 `scripts/lumos`、無 `CLAUDE.md`):修前走「裝 repo hooks」,修後走「有 vault 但還沒接上——跑 lumos init --force」。與 install、enforcement 同一判準。
  - 圖譜在 `docs/knowledge`、有 `scripts/lumos` 與 `CLAUDE.md`:修前「無 vendored 工具」,修後接 hooks。
  - 來源位置是捷徑、`~/tl`、相對路徑 `../../after`:修後 bootstrap 都 rc0,第 2 步 install 沒失敗。全域 `lumos` 的 symlink 修前、修後都指到實體路徑。
  - 結尾空白目錄名:已修好。
  - 工具鏈 repo 自己和它的 worktree、獨立圖譜 repo:`install` 不提示,`_project_wire_cmd` 回 `(None, "")`。獨立圖譜 repo 跑 `enforcement --repo .` 仍建議 `install --force`。
  - 我另外跑了 `-k reinject_preserves_outside`、`wire_cmd_edges`、`bootstrap_relative_home`、`anchor_consumer`,共 22 項,全過。
- ② 修補處的相鄰路徑:
  - init 後的完整性檢查:vendor 失敗(`scripts/hooks` 唯讀)時,修前、修後都因缺 `CLAUDE.md` 回 rc1。
  - init 時 `CLAUDE.md` 唯讀:修前、修後都 rc0,discipline 區塊照寫入。
  - 以上兩路在修前、修後一致。
  - 不一致處是 finding 1(換行結尾仍壞)與 finding 2(缺 hooks 變靜默放行)。
- ③ 新發現的同一案例修前、修後:
  - 換行結尾目錄:修前、修後都錯,見 finding 1。
  - 缺 hooks 專案:修前補齊提示、修後靜默成功,見 finding 2。

圖譜與 manifest(固定席):
- `lumos-cli-lifecycle`:INVARIANT 綁定測試 `t_reinject_preserves_outside` 3 項全過。diff 沒有碰 sentinel 之外的內容,`init --force` 建議走既有的 reinject 路徑。
- `lumos-cli-read`、`pitfalls-code-loop`、`測試假綠形態`、`bound-tests-gate`、`guard-kill`、`design-loop`、`codex-harness`:這輪沒有改到它們管的行為。
- 本輪新增的測試多數有前置斷言。兩個缺口:換行結尾目錄名、缺 hooks 的半裝專案。
- manifest:我沒查 ruff 與 lint-new,只依你給的結論。

總結:最高等級 minor
