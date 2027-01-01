severity: minor

### F1 逐場等仍照送件順序,後面場次出錯要等前面跑完才停
severity: minor
blocking: 否
引句:「逐場等,不等全部:有一場被中斷就要馬上停掉其他的」
依據:file: `governance/eval/route-benchmark/reviewer.py:85`。我在臨時副本把 `reviewer.ask` 換成假的:第 1 場睡 8 秒,第 2 場立刻丟 `OSError`,其餘睡 0.5 秒,然後呼叫 `panel(..., rounds=30)`(共 60 場)。輸出:
```
收到 第二場壞了 經過 8.0 秒;期間已發 60 /60
```
失敗情境:主執行緒只盯著目前輪到的那一場。後面任何一場丟出 `ask` 沒接住的錯(它只接 `StackError`,例如 `OSError`、解碼錯誤),要等前面各場都跑完才看得到,實際上每場最長 900 秒。這段時間工作執行緒照樣發新的付費審查,上例 60 場全部發出。

這個行為改動前就有(原本也是照順序 `j.result()`),不是本次弄壞的。但新註解和〈從零專案考題〉那條 PITFALL 寫成「有一場被中斷就馬上停其他的」,只有出錯的剛好是正在等的那一場時才成立。現有的 `t_interrupted_review_stops_paying` 只讓第一個被呼叫的場次出錯,沒有蓋到「後面場次先出錯」。

建議:改成對整批用 `cf.wait(pending, timeout=0.5, return_when=cf.FIRST_EXCEPTION)` 迴圈,每醒一次就對已完成的場次取 `result()`。這樣仍是半秒醒一次,任何一場出錯也能馬上停。另補一支「第二場先出錯」的測試。若不改行為,就把註解和 PITFALL 的說法收窄。

### F2 裝工具動作的事故筆記寫到別支檔的家,改動作時查不到
severity: minor
blocking: 否
引句:「PITFALL:共用的裝測試工具動作換個地方用就裝不起來」
依據:
- 專案根 `CLAUDE.md` 鐵則 5:「改了程式要寫說明就寫進改到那支檔的家」。
- `.github/actions/test-tools/action.yml` 列在 `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md` 的 `about_code`(第 132 行)。
- 〈測試執行器〉的 `about_code` 只有 `scripts/test_lumos.py`。這條 PITFALL 自己也寫了「動作歸 [[Systems/bound-tests-gate]]」。
- `python3.14 scripts/lumos impact --file .github/actions/test-tools/action.yml` 輸出:`只在開頭欄位登記、正文沒寫路徑的家 (1,不推) ── Systems/bound-tests-gate.md`。直接和間接關聯都是 0,沒有列出〈測試執行器〉。

失敗情境:下一個人改這支動作,例如再加一步用相對路徑讀專案檔。照指令查它的家,只會指到〈bound-tests-gate〉,那裡沒有這條教訓,雲端試跑會再次每台都裝不起來。現有測試只守 ast-grep 那一行,新加的步驟它抓不到。

建議:把這條 PITFALL 搬到〈bound-tests-gate〉,並在那篇用反引號寫出 `.github/actions/test-tools/action.yml`,讓查詢和推送筆記認得到它。

### 查過、沒列為發現的部分
- **新的執行緒訊號測試抓得到原本的錯:** 我在臨時副本把 `reviewer.py` 的等待改回 `{k: j.result() ...}`,`t_closing_the_terminal_stops_everything` 只有新案例翻紅,輸出 `(6, True, '30 秒還沒停')`。還原後全部通過。兩次都在本機 macOS 跑,Linux 沒有實跑。
- **裝工具那一行:** `ci.yml` 的四處和 `cloud-run.yml` 的一處都用本地動作路徑,`$GITHUB_ACTION_PATH/../../../` 推回的是該份專案根。這一點是讀程式判斷,沒有在 GitHub 上實跑。動作裡其他步驟不讀專案檔。
- **清理:** 我的臨時副本 `/tmp/lumos-seat-work/code-停止訊號收得到/通才-sonnet/repo` 已刪。專案工作目錄沒有改動,`git status` 只有原本就未追蹤的審查卷證資料夾。
