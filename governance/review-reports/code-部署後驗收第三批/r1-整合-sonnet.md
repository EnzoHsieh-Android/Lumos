severity: minor

本席審 r1-tests.patch 的 17 支測試,對照程式 patch 與說明同步。結論:沒有 blocker 或 major,有 4 條 minor。所有 minor 都沒有擋下標準,理由附在各條。

我在 `--shared` clone 裡實際改壞程式再跑測試(只在 clone 動,原 repo 沒碰)。基線 `-k t_deploy_cluster` 是 65 passed;下面凡寫「照綠」都是改壞後的實跑結果。

## 測試品質(鏡頭 1)

整體:17 支測試的輸入與預期大致照預期值表那一列造。S3、S5、S6、S8、S13、S17 這幾支我另外拿「版本不比」「時刻不比」「基準照推」「`>=` 改取最早」「存活事件不記」去改壞,測試都會紅,沒有「靠別的規則過」的假綠。唯一一處「同一批只擋一次」會讓放行斷言恆真的疑慮,S15 的第二次收工用了 `obj is None` 擋住了:改壞時會多印一行提醒,測試就紅。

假 kubectl 的輸出形狀(tab 分隔、結尾換行、空註記留成 `name\tuid\t\n`)跟計劃記的真 kubectl 一致。我想在本機驗 jsonpath,但 kubectl 1.36 的 `get` 沒有 `--local`,離線驗不了,只能信計劃〈依據來源〉記的實測。

1. 鉤子與 lumos 兩份版本註記規則沒有測試守同步
   - 引句:「check("S4 補:版本註記不是 1 到 20 個數字(v3、21 個 1)正規化成空字串,跟基準的空字串相同 → 不補記、不擋、基準記空字串",」
   - 改壞:鉤子 `_FB_REV` 的 `{1,20}` 改成 `{1,3}`,`-k t_deploy_cluster` 仍是 65 passed。
   - 原因:鉤子這邊只試了 `v3` 和 21 位數,沒試剛好 20 位或 4 位以上的合法值。S10 在 lumos 那邊才有 20 位的案例。
   - 失敗場景:兩邊規則漂開後,鉤子把某版本記成空字串、收據記成數字,叢集補記就永遠對不上收據,一直擋。
   - 實際影響:要版本號到 20 位數才碰得到,所以降成 minor。
severity: minor
   blocking: 否

2. 鉤子的 `stdin=subprocess.DEVNULL` 沒有任何測試守
   - 引句:「check("S2 每次讀都只帶叢集代號、namespace、3 秒請求逾時與三欄 jsonpath",」
   - 改壞:`_spawn_kubectl` 拿掉 `stdin=subprocess.DEVNULL`,跑 `-k t_deploy`(838 個斷言)全綠。
   - 缺口:PRIOR-ART ④ 的保護是靠標準輸入接空,擋要人輸入的憑證外掛。假 kubectl 沒有檢查標準輸入是不是 tty 或有沒有內容,所以改壞也不會紅。
   - 實際影響:這是「叢集保底專案才連叢集」這個決定的主要防線,但不在 S1–S17 條款裡,所以降成 minor。
severity: minor
   blocking: 否

3. 擋下訊息對正式環境的「放棄前先問人」提示沒有斷言
   - 引句:「check("S3 A 沒有收據:擋下,原因含 c1/dev、「可能不是你部署的」、帶那筆編號的放棄指令,」
   - 改壞:`_cluster_lines` 裡 `prod = not (isinstance(ent, dict) and ent.get("production") is False)` 改成 `prod = False`,65 passed。
   - 原因:`_DcLab` 清單預設不寫 `production`,所以 S3 A 輸出裡有「正式環境:放棄前先問人」那句,但沒有任何斷言看它。
   - 失敗場景:提示一旦消失,agent 會自己放棄正式環境的叢集補記而不問人。這是計劃寫的「照現有規則」。
   - 實際影響:只是提示文字,沒有條款綁它,所以降成 minor。
severity: minor
   blocking: 否

4. 兩處計劃〈做法〉寫了、測試沒覆蓋
   - 引句:「lab.world("c1", f"n{i}", {"sleep": 0.8, "out": f"a{i}\t{_dc_uid(f'a{i}')}\t{i}\n"})」
   - 缺口一:單一目標超過 500 個 Deployment 當讀不到。把 `_FB_DEPS` 改成 50000,65 passed。
   - 缺口二:輸出結尾沒換行當格式不合。拿掉 `_fb_parse` 的 `endswith("\n")` 檢查,65 passed。
   - 缺口三:同一個目標被兩個 repo 都列時只讀一次。拿掉 `_fb_targets` 的去重分支,65 passed。S2 的兩個 repo 沒有重疊目標。
   - 缺口四:`_cluster_fallback` 裡的 `_exit_on_signals()` 拿掉,65 passed。
   - 缺口五:同一個叢集補記的名字只有一部分被刪,另一部分仍要收據(`_fb_keep` 的部分過濾),S16 只造了「全不在」。
   - 實際影響:這些都不在 S1–S17 條款字面裡,所以合起來降成 minor。
severity: minor
   blocking: 否

另兩個沒標的觀察:S11 的 `via_cluster` 組數與筆數都只造 1 組 1 筆,沒有混合案例,但拿「組數」改成「是否有」只在多組時才有差,講不出一個合理的改壞,所以不標。S2 的 `took < 3.0` 時間斷言在極端負載下有抖動可能,給不出具體場景,所以也不標。

## 整合與知識同步(鏡頭 2)

沒有發現不一致。計劃〈說明同步〉逐處核對如下,都跟程式現況一致:

- 守檔筆記 `Systems/部署後驗收`:兩條 WHY 標 `superseded`,各附 `[被取代:]`;新 WHY 的 `[test:]` 都指到存在的測試(我逐一 grep 確認了 `t_deploy_cluster_first_stop_baseline`、`t_deploy_receipt_revisions`、`t_deploy_cluster_many_changes_split`、`t_deploy_cluster_switch_off_ignores_records`、`t_deploy_via_cluster_ledger`、`t_deploy_stop_receipt_scope_and_listed_names`)。
- 同一支檔的負責範圍、收工段落、新增的〈叢集保底〉節也都改了。
- `Systems/hook逾時預算` 的 WHY 有補,綁定的測試沒動。
- 第一批計劃:〈做法〉、S23 與 S29 的條款和預期值表、〈實務隱患〉不可逆、〈守衛面〉(新增段)、〈效能〉、〈依據來源〉那一列都加了「開了叢集保底的專案例外」。兩條 2027-01-31 的 REVISIT 標了 `[closed:]`,已知限制標了「部分處理」。
- 第二批計劃〈要人裁〉第 1、2 項有指到本計劃。
- `scripts/merge-claude-settings.py` 的預算註解、`scripts/lumos` 的存活清單註解、`--workload` 與 `--record-stop-block` 的說明、`deploy-verify` 的「什麼時候用」、新增的 `--via-cluster` 參數、鉤子開頭說明,都已改。
- 技能速查 `04-自檢與健康.md` 計劃寫「那幾列」,實際只改了第 8 列(驗收那一列)。第 9 列(放棄指令)沒提新旗標,但本來就不需要,所以不算不一致。

我 grep 了 `scripts`、`Systems`、`skills`、README,沒找到「不連叢集」「沒有待驗收檔就直接結束」這類沒列進同步清單、之後變假的句子。剩下的幾處(鉤子裡 `_view` 的「不連叢集」、鉤子開頭那句)都只在講讀指令那一半,仍然是真的。

## 固定席(鏡頭 3)

沒有附固定席節點,不必逐條判。就我讀到的:`Systems/部署後驗收` 與 `Systems/hook逾時預算` 這次都有同步,沒有破壞它們宣稱的合約。

## 鏡頭 4

lint-new 已知 rc0,不報規則類別。

總結:max severity 是 minor,blocking 0 條(minor 共 4 條)。

我已跑完並刪掉自己那層臨時目錄。
