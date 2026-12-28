severity: major

**F1 舊版的 uninstall、teardown、install 認不得新入口**
severity: major
blocking: 是
引句:「`lumos uninstall` 只刪捷徑與有標記的入口」
- **輸入與路徑**:新版裝好後,遇到以下任一情況:主目錄切回舊版再跑 `lumos uninstall`,或消費專案用自己的舊版複本跑 `teardown`。舊版也走同一支 `cmd_uninstall`。
- **壞在哪(解除安裝)**:
  - 舊版看到入口是一般檔,保留它,印「非 lumos 安裝物」。
  - teardown 接著清掉全域掛鉤與技能,`lumos` 指令卻還在。
  - `~/.cache/lumos/build/` 也留著。
- **壞在哪(安裝)**:舊版不帶 `--force` 的 `install` 在裝技能、同步掛鉤之前就回 2。原本重跑無害的 `lumos install`,退版後整支失敗。
- **缺口**:〈回退〉只寫了 `install --force` 一條路。S14 只測新版。
- **重現**:臨時 HOME 放一個一般檔入口,跑目前的 repo 版本:
  - `install`:`rc=2`,`⚠ …/.local/bin/lumos 已存在(→ (一般檔案)),加 --force 覆寫`,HOME 底下沒有建出 `.claude`。
  - `uninstall`:`rc=0`,`…是一般檔(非 symlink),保留不動——非 lumos 安裝物`,檔案仍在。
- file: `scripts/lumos:44843`、`scripts/lumos:44938`、`scripts/lumos:45076`
- **改法**:把入口內容寫在 repo 外的另一個檔(例如 `~/.local/share/lumos/entry.py`),`~/.local/bin/lumos` 仍是指向它的捷徑。舊版 uninstall 與 `install --force` 就照常認得,主目錄切舊版也仍能用。另在〈回退〉寫明解除安裝的走法。

**F2 全域掛鉤同步失敗時的行為沒定義清楚**
severity: minor
blocking: 否
引句:「安裝時先同步全域掛鉤,同步成功才寫新入口」
- **現況**:寫不進掛鉤檔時,`_sync_global_hooks` 不回狀態,而是在 `shutil.copy2` 丟 `PermissionError`。
- **照字面調換順序的後果**:現在的程式先做捷徑再同步,所以就算丟例外,指令仍在。改成先同步後,全新機器會留下一串追蹤,而且沒有 `lumos`,除非實作者自己接住例外。
- **重現**:臨時 HOME 把 `.claude/hooks` 設成 0500 後跑 `install`,得到 `PermissionError … check-graph-sync.py`,`rc=1`。捷徑是在例外之前建好的。
- **沒講的分支**:
  - 原本沒有捷徑時,沒有東西可以「保留」。
  - 原本已是新入口、這次同步失敗時,新入口配舊掛鉤,正是計劃說的變鬆情形。
  - Codex 那邊回 `merge-failed`、`home-not-dir`、`absent` 時,各算不算成功。
- file: `scripts/lumos:47651`、`scripts/lumos:44861`

**F3 怎麼看有沒有在用的方法是錯的**
severity: minor
blocking: 否
引句:「看 `~/.cache/lumos/build/` 有沒有東西就知道有沒有在用」
- **壞在哪**:只要成功過一次,資料夾就一直有東西。之後以下情況都已經沒在用,看起來卻像在用:
  - `python3` 換成 3.13 以下。
  - `~/.cache` 變成群組可寫。
  - 啟動檔壞掉,被入口安靜吞掉。
  - 舊版 `install --force` 把入口改回捷徑。
- **影響**:S18 要求把這個錯的判法寫進手冊。出事時也分不出是不是這個功能害的。
- **改法**:寫明可靠的判法。至少要看入口是不是帶標記的檔,並比對 `lumos X` 與 `python3 scripts/lumos X`。要能看出這一次有沒有用快取,需要一個只讀的診斷輸出,例如環境變數開啟時把退回原因印到 stderr。

**F4 python3 低於 3.14 的機器永遠不會變快**
severity: minor
blocking: 否
引句:「Python 是 3.14 以上時,讀 `MAIN` 同資料夾的啟動檔」
- **輸入與路徑**:`python3` 是 3.12,另外裝了 `python3.14`。這是工具本來支援的組態,原檔會自己找到 3.14。
- **壞在哪**:入口用 3.12 起跑,直接 exec 原檔,原檔再 exec 到 3.14。快取永遠不建,還比現在多一層啟動,而且沒有任何提示。
- **缺口**:S16 只在 `python3` 剛好是 3.14 的環境量得過。本機這個 shell 的 `python3` 是 3.14.6,雲端用 `setup-python` 指定 3.14。
- **改法**:安裝時把直譯器寫進入口,或在〈不做〉與手冊寫明這種機器不加速。
- file: `.github/workflows/ci.yml:65`、`scripts/lumos:248`

**F5 寫入口時的兩個陷阱沒有條款守**
severity: minor
blocking: 否
引句:「入口自己壞掉救不了:它是最外層。內容固定、很短」
- **寫穿捷徑**:現有入口是指到原檔的捷徑。實作若直接 `write_text`,會把 `scripts/lumos` 蓋成入口內容。S14 沒有斷言原檔位元組不變。
- **執行權限**:全篇沒寫入口要可執行。用暫存檔加改名的寫法,暫存檔常是 0600,結果是 `permission denied`。
- **改法**:S14 加兩個斷言:原檔一個位元組不變,入口可直接執行。S15 的測試要直接執行入口,不要用 `python 入口`。

**F6 主目錄搬家或刪掉後的復原說法不對**
severity: minor
blocking: 否
引句:「主目錄搬家或刪掉:入口會說找不到原檔,重跑安裝就好」
- **訊息**:照〈入口〉的三步,讀啟動檔失敗後直接 exec `MAIN`,印的是 Python 的 `can't open file`。三步裡沒有任何一步會說找不到原檔、或告訴使用者怎麼辦。
- **重跑安裝**:`lumos` 本身已經跑不起來,要用新位置的 `python3 …/scripts/lumos install --force`。`MAIN` 不同不算同一支原檔,不帶 `--force` 會被拒。
- **改法**:入口在 `MAIN` 不存在時自己印出這一句指令。

**F7 入口與啟動檔之間沒有固定的介面約定**
severity: minor
blocking: 否
引句:「入口放在 repo 外,是為了主目錄切到還沒有啟動檔的舊版本時」
- **壞在哪**:入口裝一次就固定,啟動檔跟著 git 走。日後啟動檔改了函式名或回傳形狀,舊入口有兩種結果:
  - 丟例外,安靜退回原檔,永遠不加速。
  - 回傳值在保護範圍外被呼叫,查詢直接失敗。
- **不能用時回什麼**:全篇只寫回「不能」,沒定義是什麼值。原型 `stub.py` 的 `_start()()` 若拿到 `None` 會直接 `TypeError`。
- **改法**:寫明函式名、「不能」是哪個值、呼叫結果的判斷放在保護範圍內。改介面時用什麼讓舊入口認得,也要寫。

**其他查過、沒有發現**
- **回退三步**:第 1 步成立。第 2 步帶 `--force`,舊版程式會刪掉入口再做捷徑。第 3 步,新掛鉤配新入口配舊原檔,走得通。
- **舊捷徑配新原檔**:行為與現在相同。
- **舊掛鉤配新入口**:目前掛鉤呼叫的是 `impact`、`dispatch-lens`、`lint-new`、`deploy-verify`、`enforcement`,都不在查詢清單。
- **誤刪**:新版解除安裝只刪捷徑、帶標記的入口與可信的 `build/`,沒看到會刪到使用者自己的東西。
- **固定席 `lumos-cli-lifecycle`**:不碰 CLAUDE.md 重注入,那條合約不受影響。
- **固定席 `hook信任邊界`**:掛鉤改拿 `MAIN` 後用同一套規則再驗,六份保持逐字相同,我沒看到違反。
- **固定席 `測試共用主程式`**:重用 `_pick`、`_key`、`_Runpy` 不改它們。「啟動檔多載入模組會蓋掉漏寫的匯入」這個坑同樣適用啟動檔,S12 有比對已載入模組。

最嚴重是 major(F1:舊版的解除安裝與安裝認不得新入口),blocking 1 條。
