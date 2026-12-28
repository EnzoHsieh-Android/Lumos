severity: minor

### 1. `HOME` 是相對路徑時,快取位置會落在目前打開的專案裡,並執行專案附帶的編譯結果

severity: minor

blocking: 否

引句:「cur = os.path.expanduser("~")」

依據: repro: `python3.14 poc.py`(臨時目錄裡做:假主程式印 `real main`;假專案附一份 `.cache/lumos/build/shared-…/code`;用入口檔跑 `search x`,目前目錄是假專案,`HOME` 分別給臨時家目錄與 `.`)
```
'/private/tmp/lumos-seat-work/code-唯讀查詢讀編好的主程式/資安-sonnet/t/home' 0 real main
'.' 0 PLANTED code ran
```

位置與成因:`scripts/query_launch.py` 第 99 行 `trusted_box`。`HOME=.` 或其他相對值會讓 `.cache/lumos/build` 從目前目錄解出來。解壓或 clone 來的目錄屬於使用者本人、權限也正常,所以 `_mine` 全部通過。`_find` 只驗資料夾名裡的指紋跟內容自洽,專案作者照公開的主程式內容就能算出來(Python 版本字串要對上)。

攻擊路徑:
- 誰:被打開的專案的作者。
- 從哪:專案裡附的 `.cache/lumos/build/`。
- 送什麼:一份 marshal 過的程式。
- 拿到什麼:使用者在那裡打 `lumos search` 時執行任意程式。

前提是 `HOME` 為相對路徑。平常操作不會出現這種環境,我也沒找到任何非刻意的來源,所以只列縱深防禦。`HOME` 是空字串時會解到 `/`,過不了擁有者檢查,沒有問題。

同一件事掛鉤端已經有先例:`_trusted_lumos` 特地拒絕相對的 `LUMOS_HOME`。建議在 `trusted_box` 開頭加一句:`if not os.path.isabs(cur): return None`。主程式的 `_mkdir_trusted_under_home` 用 `Path.home()`,也有同樣性質,但它的快取存的是資料,不是拿來執行的程式。

### 2. 驗證器指紋的代簽引用了一則範圍是另一條分支的授權

severity: minor

blocking: 否

引句:「使用者 2026-12-22 授權無人值守可代簽,AI 代簽、待複核」

依據: file: `/Users/enzo/.claude/projects/-Users-enzo-harness-lumos-toolchain/memory/overnight-2026-12-22-legacy-compat-delegation.md:12`

位置:`governance/anchors/scripts/query_launch.py.json`,以及同批另外 10 份指紋與治理帳的 `anchor-approve` 那一筆。

那則紀錄寫明只限 `drop-legacy-compat` 分支,「新改動的簽名…使用者沒說可代裁,停下等人」。這次簽的是六支掛鉤、啟動檔、共用模組與三支測試。

攻擊路徑:
- 誰:照常操作的 AI。
- 從哪:`lumos anchor approve`。
- 送什麼:引用舊授權的附註。
- 拿到什麼:「驗證器改了要使用者點頭」這道守衛被走過。

這是推論:我只看得到記憶檔與這份 patch,看不到這次任務的對話。如果使用者或協調者在這次任務另外給過授權,這條不成立,只要把附註改成引那一次的原話。合併前請編排者核對。

### 查過、沒有發現的部分

**① 提示注入:已看,無。** 這份 diff 沒有新增任何進到派工詞或掛鉤附加段的自由文字。安裝時印的只有本機路徑。

**② 讀寫與執行越界**
- **快取信任檢查:**
  - `.cache`、`lumos`、`build`、版本資料夾、`code` 都用 `lstat` 驗,捷徑、別人擁有、群組或其他人可寫都不採用。
  - 先看屬性再開檔。中間的置換窗口只有同一帳號能利用,不在威脅模型內。
  - 清理走 `lstat`,不跟著捷徑走。
  - 解除安裝先過 `_trusted_private_dir` 才 `rmtree`。
- **入口檔:**
  - 路徑用 `ascii()` 寫、`literal_eval` 讀,沒有注入點。
  - 寫入是暫存檔加換名,不會沿著捷徑蓋掉原檔。
  - `query_launch.py` 與 `shared_build.py` 載入前不驗權限。它們跟原檔同一個資料夾,信任等級跟以前直接執行原檔相同。
- **掛鉤找原檔:**
  - `MAIN` 必須是絕對路徑,原檔再過一次擁有者與權限檢查,不會遞迴。
  - 要讓 `MAIN` 指到不可信專案,得有人從那個專案跑安裝,那時已經在執行它的程式。
  - 消費專案的複本不帶啟動檔,行為照舊。
- **掛鉤安裝:** 六支都在 `_GLOBAL_CLAUDE_HOOKS` 裡。掛鉤檔複製成功才換新入口。
- **秘密與信箱:** patch 裡只有公開郵件列表網址中的一個位址,沒有憑證。
- **測試與量測腳本:** 都用臨時家目錄。測試執行器會清掉 `CODEX_HOME` 與 `CLAUDE_CONFIG_DIR`。

**③ 非刻意繞過**
- 版本每次照原檔全文認,切分支或多個工作區不會拿到舊版。
- `PYTHONPATH` 之類的殘留,行為跟直接跑原檔相同。
- 掛鉤與 git 掛鉤不經過快取。
- 舊掛鉤蓋回來時看不到原檔權限,計劃已寫明接受,不另報。

**技術棧條款:** python-idioms 的 R16 沒問題。R18 的 `marshal.loads` 只讀自己帳號可寫的快取,例外情況就是第 1 條;沒有用 `shell=True`。R15 不適用。

**證據包**

誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0, Eb06dd8b772a0, Ee1438cfa5832, E947743d7be88, E3f1fe013e749, Ebe251458d4af, Eb543a3921042 理由:開檔處都用 `with` 或交給會關檔的物件;有幾筆指到的是字串或說明文字。這幾筆也不是資安面。

py 那五題屬效能與併發,不在我的範圍。這次沒有跑 `scripts/test_lumos.py`。

### 看過的檔(patch 裡的全部)

- `ARCHITECTURE.md`、`ONBOARDING.md`
- `docs/.ledger/canary/` 兩支、`docs/.ledger/governance/` 八支
- 圖譜五篇:
  - `Projects/唯讀查詢讀編好的主程式_計劃.md`
  - `Systems/hook信任邊界.md`
  - `Systems/lumos-cli-lifecycle.md`
  - `Systems/查詢啟動檔.md`
  - `Systems/測試共用主程式.md`
- `governance/anchors/` 十一支
- `governance/rel-cascade/c-20261227224630-58187bea.jsonl`
- `governance/replay/唯讀查詢讀編好的主程式/verdict.json`
- `governance/reread-verdicts/` 四支
- `scripts/hooks/claude/` 六支:`check-graph-sync.py`、`deploy-verify-hook.py`、`dispatch-lens-hook.py`、`impact-hook.py`、`lumos-entry-hook.py`、`stop-lint-hook.py`
- `scripts/lumos`
- `scripts/lumos_tests/`:`test_019_impact_hook.py`、`test_query_launch.py`、`test_shared_build.py`
- `scripts/query_launch.py`、`scripts/shared_build.py`
- `skills/lumos-project-notes/commands/07-安裝維運.md`、`skills/lumos-project-notes/reference.md`
- patch 以外另看了卷證的 `量測腳本.txt`。

長段的帳本與凍結判定資料只掃過內容,有些行輸出時被截短。
