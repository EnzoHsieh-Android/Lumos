severity: clean

我讀完整份 r4-snapshot.patch(1948 行)和 r4-repair.patch,沒有找到可利用的洞。

**逐類結論**

① 提示注入:已看,無。stat 名稱是 `trace_processor` 自己定義的統計名,不是 App 可控的文字。它們經 hex 還原後在 `loss_reason` 裡截斷到 300 字,值強制轉 `int`,進 `stability.json` 的原因字串。其餘新增文字是筆記、驗證與 skill 的靜態說明。
引句:「return ("錄製檔掉了資料或有錯誤,這份不採用:" + "、".join(lost))[:300] if lost else None」

② 讀寫與執行越界:已看,無。
- 套件名已由 `lumos macrobench --check-config` 的 `MACROBENCH_PKG_RE` 限制成英數字、底線與點。`__PROCESS__` 與 `__MAX_FILE_BYTES__` 的換入因此不能夾帶設定或 shell。
- `run_id` 在 `preflight` 有檢查。
- 新增的刪檔路徑只有 `prune_old_artifacts` 和 `stop_record` 的 finally,都有擋捷徑。
- 收據讀不了時,`receipt_refs` 回 None,這次一份錄製檔都不刪(往安全方向失敗)。
- 這輪新增內容沒有新密鑰、信箱或下載網址。
引句:「if os.path.islink(fp) or not os.path.isfile(fp) or os.path.getmtime(fp) >= cutoff:」

③ 非刻意一步繞過守衛:已看,無。
- 清理收據保護:`receipt_refs` 認不出任何一份收據時整批不刪。
- 捷徑:cycle.pftrace 本身是捷徑、或所在的 run 目錄是捷徑,都不刪。
- Ctrl-C 或 SIGTERM:拉檔被打斷時,半截檔在 finally 刪掉,例外照常往上丟,不會把半截檔當成功。
- 殘留環境:收集腳本沿用既有的 `env -u PYTHONPATH` 與 `python3 -P`,新增程式沒有改這一層。
引句:「finally:   # 拉到一半逾時、斷線或被中斷(Ctrl-C、SIGTERM 照樣往上丟):半截檔不留(量測那段可能近 GB)」

**修補與正常路徑的行為證據**

- 驗證對象:修補提交 ac08423b 的 `prune_old_artifacts` 和 `receipt_refs`,原樣從該版收集腳本抽出,在 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/資安-sonnet/t` 下的臨時專案跑。
- 修前(1a25843f)的行為:`prune_old_snapshots` 只刪 `heap-*.pftrace`,完全不碰 cycle.pftrace。這是讀碼對照,我沒有另跑修前版本。
- 修後(ac08423b)實跑結果,輸入是 4 份超過 7 天的 cycle.pftrace 加一份收據 manifest:

| 輸入 | 期望 | 實際 |
|---|---|---|
| 沒有收據指著的 run1 | 刪除 | 已刪 |
| 被收據 manifest 指著的 run2 | 保留 | 保留 |
| run3 的 cycle.pftrace 是指向 outside 的捷徑 | 捷徑與 outside 原檔都不動 | 都還在 |
| manifest 內容是壞掉的 `{bad`,重造 run1 | 整批不刪 | run1 的 cycle.pftrace 還在 |

- 歸因:這四項都是有證據的修復後行為成立,沒有發現回歸。
- 未驗範圍:`stop_record` 的 finally 與拉檔中斷、`loss_reason` 的行為是讀碼判斷,我沒有跑;`test_lumos.py` 也沒有跑。這個鏡頭另一個因素是 `adb pull` 若遇到預先放好的 `cycle.pftrace` 捷徑會寫穿到別處。我認為這是既有行為且不在本次修補範圍,run 目錄是新建的、被佔用就擋下。

臨時目錄 `/tmp/lumos-seat-work/code-穩定性錄製防截斷/資安-sonnet` 已照指令用 `rm -rf` 刪除。
