severity: clean

資安鏡頭沒有發現,所以沒有保密段。

### 逐類結果
- **①提示注入:無。** 這一輪的修補沒有新的自由文字進到派工詞或掛鉤附加段。
- **②讀寫與執行越界:無。** 沒有新的寫入路徑、開程序路徑、shell 插值、密鑰或私人信箱。
- **③一步繞過的守衛:無。**
  - `LUMOS_COMMAND_NOTES` 加進 `_ENV_USER` 不會讓任何檢查變鬆。`scripts/lumos` 裡 `_ENV_USER` 只有定義處,用它的是登記表的考題。
  - 真正讀這個變數的是 `command-notes-hook.py`。它只決定要不要推筆記,不是放行閘。
- **R15、R16、R18:** 合併器仍用參數清單開子程序。拿掉 `env=` 後改成原樣繼承環境,沒有新的秘密進 log。

### 公開內容
- **放行清單:** 新增的 7 筆 `secret:` 我照 `_ss_fp` 的算法重算指紋,7 筆都對得到原行,內容全是假值:
  - 告警放行清單的識別雜湊;
  - `admin:abc123XYZ` 這類考題假帳密;
  - `0123456789abcdef` 順序數字;
  - 審查報告引用上述三者。
- **信箱樣式:** 命中的是公開郵件列表的 Message-ID 與 `example.invalid` 假信箱。
- **未修弱點:** 沒看到寫出未修弱點的重現步驟。計劃筆記有兩處「有一條資安發現,細節待修好後補」,沒有任何細節。
- **掃描範圍:** `docs` 與 `governance` 是用型樣掃的,沒有逐字讀完。

### 三問
**1. 三支紅修對了嗎?** 修後三支各單跑一次都綠,沒看到考題被改鬆。

| 考題 | 結果 |
|---|---|
| `t_merge_prune_only` | 2 passed、0 failed |
| `t_env_names_registered` | 22 passed、0 failed |
| `t_impact_r1_kts_and_once` | 11 passed、0 failed |

`t_merge_prune_only` 我另用假家目錄直接跑合併器:

| 假家目錄 | `--prune-only` | 預設模式 |
|---|---|---|
| 沒放掛鉤檔 | 不加 | 不加 |
| 放了掛鉤檔 | 不加 | 加回 |

所以先放掛鉤檔之後,考題才分得出兩種模式。修前版本的考題我沒有跑紅,因為本席不開複本。

**2. 有沒有弄壞別的行為?** 資安面沒有。有一件非資安的事請別席或編排者處理,不列發現:
- **現象:** 標準輸出被關掉(`>&-`)時,`merge-claude-settings.py` 入口新增的 `sys.stdout.reconfigure` 會丟 `AttributeError`,設定完全沒寫。
- **兩版對照:** 同一個假家目錄下,修後版 rc=1,`settings.json` 仍是 `{}`。修前版(`702aa398` 的同一支檔)rc=0,寫出 4306 位元組。
- **歸因:** 有證據的修復回歸。
- **影響:** 要刻意關掉標準輸出才會踩到,平常操作不會。最小改法是先判 `sys.stdout is not None`。

**`_run_one_by_one` 會不會默默沒推(只讀碼,沒實跑):** `_run_impact` 回 `None` 卻不記原因,只有 lumos 最後一行剛好印 `null` 這一種情況。那時 `notes_for_changed` 的 `fails[-1]` 可能對空清單取值。真的 lumos 預期不會印這個,我不列發現。

**3. 新函式跟同類比:** 這一輪沒有新函式。

### 固定席筆記
| 節點 | 判定 |
|---|---|
| `lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容) | 不影響,修補沒碰重新注入那段 |
| `bound-tests-gate`、`guard-kill`、`lumos-cli-read` 的合約 | 不影響,沒碰 `code-loop check`、guard kill、search。合約綁的測試我沒跑 |
| `測試假綠形態` | 不影響,`t_merge_prune_only` 補上掛鉤檔後,現場才真的成立 |
| `改檔前推播` | 不影響,`impact-hook.py` 只改了沒有失敗原因時不記 |
| `測試執行器`、`pitfalls-code-loop` 與只列名的節點 | 從 diff 看沒有資安面牽連,沒有逐篇讀 |

表態記錄裡沒有資安相關的宣稱需要反駁。

**沒驗:** Windows、非 UTF-8 碼頁的實機、舊版 Python 重跑那條路、`uninstall` 端到端、全套測試。

實驗資料夾已照指定指令刪除,沒有留下背景程序。

**總結:** 資安面 clean;另有一件關掉標準輸出時的非資安回歸,供別席處理。
