severity: minor

## 三問

**1. 分層與依賴方向跟既有一樣嗎?** 大致一樣,只有筆記登記漏了一處(F1)。
- `prep` 與 `shards` 用 `uses: ./.github/actions/test-tools`(`.github/workflows/ci.yml:106`、`:158`)。兩個工作都先 checkout、裝 Python,才呼叫它。
- 這是 repo 第一個本地共用動作,`.github/workflows/` 底下只有 `ci.yml` 一支,沒有別的寫法可以對照。
- `gates`(`ci.yml:208`)本來就不裝工具,現在也沒裝。
- 五支工具的安裝步驟,我拿舊版 `prep` 那份跟新動作比過,扣掉 `if`、註解和 `shell: bash` 後逐行相同,版本與雜湊沒變。
- 多出的 `shell: bash` 會帶 `pipefail`。動作裡唯一的管線是 `echo | sha256sum -c -`,不受影響。

**2. 命名與錯誤處理跟既有一樣嗎?** 步驟名、重試、雜湊比對都照舊。有兩支測試的失敗訊息還指向舊位置(F2)。

**3. 有沒有引入第二種做法?** 沒有。
- 測試的 `_ci_split_action`(`scripts/lumos_tests/test_056_drift_code.py`)只是把動作內容縮排後交給既有的 `_ci_job_steps`,沒有另寫解析器。
- `scripts/ci_all_green.py:43-45` 仍只用主程式的 `_ci_split_jobs` 讀流程檔,這次沒改到它。

**推翻「不另立共用動作」的理由:站得住。** 原裁定是在三支工具、兩個用處時定的。現在是五支,兩份各約 90 行,靠逐字比對的測試守著。單憑這點就夠。理由裡的「雲端試跑會變成第三份」,我在圖譜裡沒找到對應的計劃,只能當附帶理由。

**測試有沒有變弱:沒看到。** `-k t_ci_yml` 是 60 過 0 紅。原本「兩邊逐字相同」的檢查,改成「兩邊都用同一份、`ci.yml` 不另抄、動作裡五支都在」,改壞案例也有對應。

## F1 — 新的共用動作沒有登記到管它的筆記

severity: minor
blocking: 否
引句:「description: 裝釘死版本的 ast-grep、detekt、compose-rules 外掛、gitleaks、oasdiff」

- `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:114-117` 的 `about_code` 列了 `.github/workflows/ci.yml`,沒有 `.github/actions/test-tools/action.yml`。
- 同一篇第 8 行的職責寫明包含「測試要的外部工具安裝」,而這件事現在搬到新檔了。
- 第 102 行的既有 PITFALL 也寫:一般檔案拆檔時,要把新檔登記進家的 `about_code`。
- 實跑 `lumos impact --file .github/actions/test-tools/action.yml`,直接與間接關聯都是 0。`ci.yml` 則會帶出 `bound-tests-gate`。
- 後果是以後只改這支檔升工具版本時,相關筆記和固定席合約不會被推出來。
- 提交前的閘沒擋,因為 `.yml` 不在程式副檔名清單裡(`scripts/lumos` 的 `_NODEHOME_CODE_EXTS`)。

建議:用 `lumos append` 之類的指令,把這支檔加進 `bound-tests-gate` 的 `about_code`。

## F2 — 兩支測試的失敗訊息仍說工具由 ci.yml 下載

severity: minor
blocking: 否
引句:「測試要用的五支外部工具:版本、雜湊、下載方式只寫這一份。線上檢查的準備與全套分片都用它,升版只改這裡。」

- `scripts/lumos_tests/test_088_push_queue.py:281` 寫「CI 上一定要有 compose-rules 外掛(ci.yml 下載釘版本,…)」。
- 同檔 `:1032` 寫「CI 上一定要有 detekt 1.23.8(ci.yml 下載釘版本)」。
- 安裝已經搬走。CI 因缺工具翻紅時,訊息會把人帶到 `ci.yml`,那裡只剩一行 `uses:`。

建議:兩處改指 `.github/actions/test-tools/action.yml`。

不對齊共 2 條,其中 major 0 條
