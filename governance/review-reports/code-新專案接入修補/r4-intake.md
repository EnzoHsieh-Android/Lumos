# code-新專案接入修補 r4 收貨紀錄(未記帳,停在這裡等人裁)

第 4 輪(使用者 2026-12-04 裁「再加一輪」後的加開輪)。八席全回:原 7 席(正確性、資源、邊界、合約與圖譜、通才、架構對齊、資安)加一席世界鏡頭,都是 sonnet,沒派外家席。審材 1882 行超過上限,拆包:正確性、資源、邊界、通才、架構對齊審 r4-code.patch(1273 行),合約與圖譜、資安、世界拿整份 r4-snapshot.patch。報告從各席逐字稿原樣存檔,八份都已是正規化格式、引句全數錨定。收貨時 repo 沒被席位動過。

**本輪有 1 條 major(正確性席 #1),照使用者指示「第 4 輪再沒過就停」:這一輪不修補、不記帳、不再 cap-decision,攤給使用者裁。** 下面是判讀與建議修法,都還沒動程式。

## 發現一覽(id 照席位與報告條序)

| id | 席 | 等級 | 一句話 | 編排者判讀 |
|---|---|---|---|---|
| 正1 | 正確性 | major | 圖譜放在 `docs/knowledge`(`_vault_in` 支援的佈局)、沒工具檔的專案,提示教 `lumos init --force`;`cmd_init` 只在既有圖譜名以 `-knowledge` 結尾時沿用名稱,否則用 repo 目錄名另建 `docs/<repo>-knowledge`,之後所有指令指向空的新圖譜、原筆記被遮住 | 成立:編排者讀 `cmd_init` 取名那段確認(既有圖譜名不以 -knowledge 結尾就 `_slugify_vault(root.name)`)。根在 init 的取名,提示把人導過去 |
| 正2 | 正確性 | minor | 已 vendor 的舊專案只缺 CLAUDE.md(例:CLAUDE.md 被 .gitignore)時,bootstrap 從接 hooks 變成中間態教 init --force | 行為改變是刻意的(缺 CLAUDE.md 算沒接上),但沒測試釘住 |
| 源1 | 資源 | minor | enforcement 在 `docs/` 讀不了時,新加的判準呼叫沒包 OSError,traceback rc1(install 提示有包) | 成立;席位兩版實跑:96297778 rc0,d7e02266 起 rc1 |
| 邊1 | 邊界 | minor | 取 git 根用 `rstrip("\n")` 會把目錄名自己的結尾換行也吃掉,已接上被判成沒接上 | 成立;正解是只去一個換行(`removesuffix("\n")`) |
| 邊2 | 邊界 | minor | 接上判準不看 `scripts/hooks`:缺掛鉤檔的半裝專案,bootstrap 設 hooksPath 到不存在的目錄並印成功 | 成立;第 3 輪把 bootstrap 改用新判準造成(三席同報:邊2、通2、合3) |
| 合1 | 合約與圖譜 | minor | 開場提醒只寫「缺工具檔的是 init --force」,沒提缺 CLAUDE.md | 措辭不全 |
| 合2 | 合約與圖譜 | minor | Systems/lumos-cli-lifecycle 的 bootstrap 四分流 KEY 行、Projects/bootstrap一鍵對稱_計劃 仍是舊說法(看 merge-claude-settings、中間態教 lumos init) | 成立,第 3 輪漏改 |
| 合3 | 合約與圖譜 | minor | 同邊2(缺 merge-claude-settings.py 與 scripts/hooks 時被判已接上) | 同邊2 |
| 通1 | 通才 | minor | 同邊1(結尾換行) | 同邊1 |
| 通2 | 通才 | minor | 同邊2(缺 scripts/hooks 時 bootstrap 設 hooksPath 並報成功;修前不設) | 同邊2 |
| 架1 | 架構對齊 | minor | 取 git 根兩處改 `rstrip("\n")`、cmd_init/teardown/deinit 三處仍 `.strip()`,bootstrap 與它呼叫的 cmd_init 對同一目錄可能算出不同的根 | 成立;同邊1 一起處理時一次改齊 |
| 架2 | 架構對齊 | minor | 「冒號後空的前綴」判法照抄成三份,沒抽共用函式 | 抽象不一致,不是第二種做法 |
| 安1 | 資安 | minor | 陌生 repo 擺圖譜、空 scripts/lumos、CLAUDE.md 加自己的 scripts/hooks,bootstrap 不經確認就把 hooksPath 設過去 | 修補前用一個空的 merge-claude-settings.py 一樣湊得齊,不是新洞;縱深建議:接 hooks 前比對掛鉤檔指紋 |
| 安2 | 資安 | minor(推論) | bootstrap auto-init 時 cmd_init 自己印的路徑沒過 `_kill_esc` | cmd_init 的既有輸出,不在 diff |
| 世1 | 世界 | minor | 提示導去 init --force,init 不出聲地把專案自己的 core.hooksPath(例 .husky)改成 scripts/hooks;pre-commit、prek 遇到 hooksPath 有值會拒絕安裝,lefthook 要求 --force | 既有行為,已記在 Issues/enforcement對新clone專案教install--force接不上掛鉤 |
| 資源席其他 | — | — | — | 無 |

## 建議修法(未實作,等裁)

- 正1(major):`_project_wire_cmd` 遇到圖譜目錄名不是 `*-knowledge`(即 `docs/knowledge`)時,給的指令要能沿用這個圖譜——兩個方向擇一:①讓 `cmd_init` 認得 `docs/knowledge` 當既有圖譜(取名不另起);②提示對這種佈局不給 init --force、改說明要手動遷移或帶 `--name`。②改動小、不動 init。要補「docs/knowledge 佈局照提示跑之後不長第二個圖譜」的案例(照提示真跑一次)。
- 邊2/通2/合3:接上判準把 `scripts/hooks` 也算進「缺什麼」(缺就給 init --force),bootstrap 與 init 後完整性檢查跟著同一判準;補缺掛鉤目錄的案例。
- 邊1/通1/架1:取 git 根統一只去一個結尾換行,這次改動的兩處與 cmd_init/teardown/deinit 一次改齊(或抽一支小函式共用)。
- 源1:enforcement 的判準呼叫比照 install 提示包 OSError。
- 合1/合2:開場提醒括號補「缺工具檔或 CLAUDE.md」;lifecycle KEY 行與 bootstrap 計劃的中間態說法照現行判準改寫。
- 擬放行:正2(刻意的判準改變,補一個測試釘住即可,或併入修補)、架2、安1、安2、世1(既有行為,已有 Issue)。

## 修補因果核對(第 3 輪修補 d7e02266 → 9be80f40)

| id | 歸因 | 依據 |
|---|---|---|
| 邊2、通2、合3 | 修補造成 | 第 3 輪把 bootstrap 分支改用 `_project_wire_cmd`;同一現場修前教補齊、修後設 hooksPath 並報成功(通才、合約兩席兩版實跑) |
| 合1、合2 | 修補造成(文件) | 開場提醒括號是第 3 輪新寫;KEY 行與計劃在第 3 輪改判準時漏改 |
| 邊1、通1、架1 | 非回歸 | 修前 `.strip()` 對結尾換行一樣錯;修補只修好結尾空白 |
| 正1 | 未判定(非第 3 輪) | d7e02266 與 9be80f40 對同一專案都教 init --force;提示改教 --force 是第 1 輪修補引入,init 取名缺陷在基準版就有 |
| 正2 | 非第 3 輪 | 相對基準版 96297778 的行為改變;d7e02266 未另跑 |
| 源1 | 非第 3 輪 | 96297778 rc0,d7e02266 與 9be80f40 都 rc1(第 1 輪修補起) |
| 安1、安2、世1、架2 | 非回歸 | 既有行為或既有寫法 |

## 狀態

這一輪的帳沒記(記帳要附處置集合,major 只能折、折就要修;依指示停在這裡)。r4 的派工單、凍結材料、八份席報告與這份收貨紀錄都在卷證目錄。使用者若裁再修,下一步是照上面修法修、先紅後綠、記 r4 帳、fix-check;修完之後還要對最新凍結材料再派全新席與資安席,才符合手冊。

## 人裁後的處置(2026-12-04)

使用者在對話裡裁:正1 不修,接受風險收尾。依據:`docs/knowledge` 是工具鏈自己圖譜的舊名,現在的標準是 `docs/<專案名>-knowledge`;在 harness、orca 等常用目錄往下 4 層找不到任何還用舊名的專案;init 取名這段是 Projects/bootstrap一鍵對稱_計劃 早就記下的殘留 F9,不是這批造成的。使用者原話:先問「哪些叫 docs/knowledge?這不是標準名稱吧」,編排者提議人裁接受風險、放行收尾,使用者回「好」。另開 Issues/舊名圖譜佈局docs-knowledge該移除支援或修init 追蹤。

人裁也定了:這一輪不再做任何程式改動(改了就要再審一輪),只做不動程式的處置。所以第 4 輪 15 條全部附理由放行,沒有折入:
- 正1(major):人裁接受風險,另記 `loop cap-decision --decision accept-risk`;追蹤見上面那篇 Issue。
- 正2、源1、邊1、通1、架1、邊2、通2、合3:都要改程式才修得掉,依人裁不在這次改。建議修法寫在上面〈建議修法〉,集中追蹤在 Issues/接上判準與取git根的剩餘小毛病。
- 合1、合2:文字說法(開場提醒措辭不全、lifecycle KEY 行與 bootstrap 計劃仍是舊判準的說法);改了會讓推上去的內容跟審過的版本不一致,一併延後,同記在 Issues/接上判準與取git根的剩餘小毛病。
- 架2、安1、安2、世1:同上〈編排者判讀〉,既有行為或抽象不一致,不修。
