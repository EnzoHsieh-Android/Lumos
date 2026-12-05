severity: minor

審查範圍:r2-pack-code.patch、r2-pack-test.patch,以及 r2-repair-review.patch 的程式與筆記部分。我在臨時目錄用修後版本跑了 `-k sgfix_new_code`,16 項全綠。

## G1 重下指令的引號保護沒有測試守著
severity: minor
blocking: 否
file: `scripts/test_lumos.py:162630`(`t_sgfix_new_code_missing_teaches_order` ⑤b、⑤c)
失敗場景:我把 `_cmd_new_code_blocked` 裡的 `_sh_quote(str(x))` 改成 `str(x)`,16 項測試照樣全綠。
- 原因:測試用的 `_SGFIX_RESP` 是「負責這一塊的程式規則,不管畫面長怎樣」,沒有空白也沒有 shell 特殊字元。測試用的檔名 `src/a.py`、`-dash.py` 同樣沒有。
- 後果:`_sh_quote` 被拿掉或退化時,節點名、路徑或 `--responsibility` 含空白、中文空格、`$`、引號的重下指令就不能照貼,測試抓不到。這正是 r2 自己的案例表標明「未覆蓋」的 G3。
歸因:有證據的原有漏查。
- 修前:`_shlex.quote(str(x)) for x in redo` 已存在(2431062dd 的 scripts/lumos 第 36419 行),修前的 ⑤ 測試也只用同一組無空白值。
- 修後:同一組值,上述變異存活。
- 這不是修補自己引入的回歸。
引句:「check("⑤b 照貼重下指令 → rc 0、建成,about_code 有 src/a.py、responsibility 照留",」

## 三問
1. 原問題的修復效果:r2 修補把 new 的 `--code` 理由改成逐支收齊,重下指令改成 `--code=值`、`--responsibility=值`。
   - 開頭是 `-` 的值(⑤c、⑤e)照貼重跑 rc 0,值原樣。這兩項在修後版本實跑綠。
   - 找不到混目錄(⑤d)兩種理由都印,也有先規格那句。實跑綠。
   - 我沒有重跑修前版本的這些案例。
2. 修補處的相鄰路徑:
   - `_about_code_path` 的其他呼叫端(`scripts/lumos:13069` 的 lint、`cmd_new`、append)仍成立。lint 那支沒帶 `with_kind`,維持兩值回傳。
   - `cmd_new` 內部呼叫 `cmd_append` 寫 about_code 時,env 是建檔前載入的,查不到節點,所以不會多印先規格那句。
   - 事故節點、目錄、絕對路徑、跑出 repo、圖譜資料夾、大小寫各路徑的斷言(⑥ 到 ⑨)都過。
   - `_spec_gate_low_not_red` 只有一個呼叫點(`scripts/lumos:16980`)。low-after-impl 只在「沒有相符留痕、全綠」那條分支記,測試 ⑥、⑦ 對照過。
3. 新發現的同一案例:只有 G1,結果見上。

## 已驗主張(證據)
| claim | input | expected | case_source | before/after | attribution |
|---|---|---|---|---|---|
| new 的 `--code` 理由逐支收齊 | `--code <找不到> --code src` | rc 2、兩種理由都印、有先規格那句 | 計劃範圍 1 | 修後綠(實跑 ⑤d);修前未重跑 | 未判定修前行為 |
| 值開頭是 `-` 的重下指令照貼可用 | `--responsibility=-…`、`--code=-dash.py` | 重跑 rc 0、值原樣 | 計劃 S1 | 修後綠(實跑 ⑤c、⑤e);修前未重跑 | 同上 |
| `_about_code_path` 回傳形狀向下相容 | lint 兩值解包(`scripts/lumos:13069`) | 不壞 | 讀碼追呼叫端 | 預設 `with_kind=False` 維持兩值 | 無回歸 |

## 未驗範圍
- 修前版本的行為沒有重跑。
- 全套測試、lint-new、`-k sgfix` 的其他三支(append、空節點、規格閘補法)沒有跑。
- 範本 §5 停點與 SKILL.md 的改動只讀了 diff,沒跑 `t_sgfix_impl_template_has_spec_gate_stop`。
- 圖譜、治理帳寫入的併發與非 POSIX shell 的 `--code=` 引號,不在範圍內。

## 固定席判定
固定席節點有七個。這次改動的程式區段是 new、append、`_about_code_path` 與規格閘補法。
- 沒有碰 `search` 預設排除 superseded、`--json` stdout 恰一行、`re-inject` 的 sentinel 區段、設計審處置閘第五步。這幾個判無牽連。
- low-after-impl 事件走既有的 `_gate_event_or_warn`,寫入失敗只印警告、不改判定,沒破壞治理帳合約。
- 固定席「還原翻紅釘必須配前置斷言」:新測試 `t_sgfix_low_not_red_stub_value_hint` 有「★前置★」斷言,符合。
- 固定席「綁的測試逐支真跑」:不是我跑的範圍,留給推送閘。

最嚴重 severity:minor;blocking 共 0 條
