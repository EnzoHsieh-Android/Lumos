severity: major

## F1 別的專案裝到的測試包會帶到新測試,那裡卻沒有 `shared_build.py`
severity: major
blocking: 是,照字面實作後,消費專案跑測試包可能變紅。
引句:「一支檔兩種身分,只用標準函式庫,只給工具鏈本體用、不裝進別的專案。」

**問題:**
- 消費專案裝的 `scripts/test_lumos.py` 是單檔包:入口加上 `scripts/lumos_tests/` 全部分檔。
- 所以新增的 `t_shared_build_*` 會被裝進別的專案,但 `scripts/shared_build.py` 不在安裝清單裡。
- 計劃只處理了「執行器發現檔不在就不叫」,完全沒講新測試要怎麼略過。現有慣例是 `_need_src("scripts/…")`。
- S5「另一個沙盒不帶這支檔」講的是執行器行為,不是新測試本身在消費專案的行為。
- 另外,「檔在就叫」只看檔名。`shared_build.py` 這個名字很普通,消費專案自己有同名的 `scripts/shared_build.py` 時,執行器會把它當工具的檔去呼叫 `start`。

**失敗情境:**
- 消費專案 `lumos update` 之後跑測試,S1 到 S6 的測試找不到 `shared_build.py`,丟例外判紅。
- 消費專案有自己的同名檔而沒有 `start` 函式,整套測試在開跑時就當掉。

**要補:** 新測試一律 `_need_src("scripts/shared_build.py")`。執行器的開啟條件加一個「這是工具鏈來源 repo」的判斷(例如沿用 `skills/lumos-project-notes` 是否存在)。

**佐證:**
- file: `scripts/lumos:46004`(`_suite_bundle`)
- file: `scripts/lumos:46035`(消費端拿單檔包比對)
- file: `scripts/lumos:45585`(`_VENDORED_TOOLKIT`,不含新檔)
- file: `scripts/test_lumos.py:227`(`_need_src`)
- file: `scripts/lumos_tests/test_088_push_queue.py:1443`(現有慣例)

## F2 推送掛鉤成功時看不到「不共用」那一句
severity: minor
blocking: 否,只影響看不看得到,不影響測試結果。
引句:「一直沒共用而沒人發現:執行器結尾每次都講,線上與彙總端都看得到;S5 看假測試真的用到。」

**問題:**
- 推送掛鉤不走執行器的預設切片彙總,是自己帶 `--shard` 開各片,輸出導到記錄檔。
- 全綠時只挑印「關鍵字子集:」那一行和略過提示;紅了才留完整記錄。

**失敗情境:** 本機換了虛擬環境的 Python,`start` 每次都回「不共用」。推送只是變慢,掛鉤輸出裡一個字都沒有。計劃的回頭條件要到 2027-03 才重量,而且量的是雲端。

**要補:** 掛鉤照印「關鍵字子集」那一行的方式,撈出「不共用主程式」那一行;或在隱患段明寫掛鉤看不到。

**佐證:** file: `scripts/hooks/pre-push:1275`、`:1286`(`grep -h -m1 '^關鍵字子集:'`)

## F3 `runpy.run_path` 走主程式時行為不同,計劃的兩種用法表沒列到
severity: minor
blocking: 否,我的小實驗裡離開碼相同,現有測試沒看到會因此變紅。
引句:「擺成跟直接執行一樣再開跑:`sys.path[0]`」

**問題:**
- 測試分檔裡有多支包裝小腳本用 `runpy.run_path` 跑主程式。
- `run_path` 也會問 `sys.path_hooks`,所以內容相同時,它改走「目錄或 zip」那條路。
- 實測(原型):共用時,主程式所在資料夾留在呼叫端的 `sys.path` 裡;不共用時沒有多任何東西。原因是 `_run_main` 把 `run_path` 插入的那一項換掉了,`run_path` 事後移不掉。
- 另一個情形:原型的 `start` 也在執行器自己身上 `install`。那裡沒有 `usercustomize` 這個模組,我在同一程序裡呼叫 `runpy.run_path(主程式)` 得到 `KeyError: 'usercustomize'`。我用語法樹掃過測試檔,目前沒有同程序直接呼叫的。

**失敗情境:** 以後有人在測試程序內用 `run_path` 載主程式,只在整套或 `--suite` 時紅、`-k` 單跑時綠。包裝腳本裡靠 `sys.path` 判斷的斷言也會有同樣差異。

**要補:** 二選一。掛鉤只在程式啟動那一次生效;或 `_run_main` 不依賴 `sys.modules["usercustomize"]`,並在 S1 加 `run_path` 這個叫法。

## 合約與事故節點逐條判
- `Systems/bound-tests-gate` 的合約(綁定測試真跑、任一紅就擋):不受影響。該閘用 `-k` 跑,依計劃不開共用,判紅仍看離開碼。
- 同篇的 `sitecustomize` 那條:不受影響。新機制用的是 `usercustomize`,掛鉤與閘沒有設這個環境變數。
- `Systems/測試執行器` 預設切片、中斷收尾、訊號遮罩各條:不受影響,各片是獨立程序、各自呼叫 `start`,沒有改訊號處理。
- 同篇 `_suite_text()` 那條 RULE:不受影響,但新測試若要掃測試原文須照走。
- 同篇消費專案相關(入口零支測試回 2):不受影響。消費端的問題是另一件,見 F1。
- `Systems/anchor-integrity`:新檔進 `ANCHOR_FILES` 後,消費專案會按安裝清單取交集,不會被提醒檔案不存在。

## 看過沒問題的節
- 需求原話、工作單、範圍:沒問題。
- 簽章清單、`ARCHITECTURE.md`(沒有逐檔列 `scripts`)、新開 Systems 筆記:沒問題。
- 線上檢查只印最後 25 行、子集與分片都會印到:跟 `.github/workflows/ci.yml` 一致。
- `scripts/cloud_run.py` 只讀 `per_test` 與 `skipped_names`,摘要多一欄不會弄壞它。
- `scripts/suite_split.py`、S8 引用的 `t_codeloop_check_tension_warns`:存在,沒問題。
- 不做、回退、依據來源:沒問題。
- 預期值表:除 F1、F3 外沒問題。

blocking 共 1 條(F1)。模型:Claude Sonnet 5.6(`claude-sonnet-5-6`)。
