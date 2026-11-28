# M7 Test Spec — Display UX 完整化

- Status: **Verify PASS**（修正版在 Raspberry Pi 5 通過 `M7-T01`–`M7-T05`）
- Milestone: [`docs/milestones/M7.md` §9](../milestones/M7.md)
- Product & Implementation Authority: [`docs/display_spec.md` §7](../display_spec.md#7-m7-選定的-display-ux)、[`docs/implement/ch08_display_arbiter.md` §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)

---

## 1. 價值與風險篩選（Value & Risk Check）

### 1.1 納入驗證的核心產品失敗風險

| 風險編號 | 產品失敗風險 | 對應測項 |
| :--- | :--- | :--- |
| `R1` | 活動切換分兩次寫入造成 StatusBar／Main 短暫錯配或雙倍 SPI 刷新；非法欄位／越界索引被接受；WAKE 128×128 圖幀上方舊像素覆蓋現行 StatusBar；離線套件漏包 M7 素材 | `M7-T01` |
| `R2` | 單靠 `StateChanged` 猜測來源或接受過期 session／turn，導致未驗證文字、raw payload、`look` 中間觀察或舊版 `查看中／傳送中／已中止／說話：` 曝光；跨回合殘留歷史；換行切壞句末標點或關閉 `SET-SHOW-SESSION-CONTENT` 仍洩漏對話 | `M7-T02` |
| `R3` | 打字機拆碎組合字元、串流追加時重播前綴、動畫錯誤修正前綴、延遲 Speak／SM 主流程、堆積遲到幀，或在 `INTERRUPT`／`IDLE`／`ERROR`／`Fullscreen`／`stop` 後殘留背景 tick | `M7-T03` |
| `R4` | Boot／Shutdown 動畫阻擋啟動或關機、結束後面板未全黑、小動畫搶占 Fullscreen 或移動文字、IDLE 60 秒未黑屏保護、背景音量／MQTT 誤喚亮螢幕、WAKE 喚回閃出過期 IDLE，或重複回合／故障降級殘留 timer | `M7-T04` |
| `R5` | 模擬測試通過，但實機 Pi 5 + SSD1351 SPI 更新下出現肉眼閃爍／撕裂、拖慢語音回應、12×12 圖示或深綠／深黃背景 38% 停用能力圖示不可辨識，或待機／關機後實體面板未全黑 | `M7-T05` |

### 1.2 明確排除與不納入項目

1. **禁止自動雜湊與行政關卡**：測試與啟動流程不得自動計算或驗證 source、patch、config、model、artifact、evidence 或文字之 SHA／digest；不納入 signature、freeze、authorization JSON、通用 close-proof 或 owner enumeration。
2. **不重測已封存基線與淘汰草稿**：M3–M6 Accepted baseline 不重開重測；未入選的 `D01–D11` 比較稿、POC `STYLE-01／02`、GIF 設計檔、`SI-02` 舊動態圖示與 Progress 畫面不列入測項。
3. **禁止假綠燈**：不得使用 `assert True`、無條件 `skip` 或繞過 `Oled128Renderer`／`DisplayArbiter` 的空殼 mock 充當通過依據。Lifecycle assertion 僅保留於直接驗證打字機、動畫、60 秒待機與關機收斂之 `M7-T03`–`M7-T05`。

---

## 2. 執行分層與門檻（Execution & Gate Contract）

1. **Portable 自動測試（Workstation 開發期 + Raspberry Pi 5 必跑）**：
   ```bash
   python3 -m pytest -v --timeout=60
   ```
   涵蓋 `M7-T01`–`M7-T04` 與既有回歸測試。`Oled128Renderer`／`DisplayArbiter` 保留 M3–M6 既有 templates 相容性（`ch08` §12），而 M7 產品 presenter／lifecycle 改用 §7 新契約（若既有單元測試直接鎖定已被 `display_spec.md` §7.1 取代的舊字串如 `接收中／回應中／已中止／查看中／傳送中`，Developer 僅對齊該處預期至 §7，不改寫 M3–M6 歷史規格）。
2. **Raspberry Pi 5 + SSD1351 硬體與真人驗收（Pi Verify 必跑）**：
   ```bash
   python3 -m pytest -v -m rpi --timeout=120 tests/milestones/test_m7_display_ux.py
   ```
   涵蓋 `M7-T05` 實機自動斷言與 SSD1351 真人視覺判讀。
3. **Commit 前置邊界**：所有程式碼、測試與工作樹內 M7 素材（`src/sbd/core/display/assets/`）必須在 Raspberry Pi 5 對**待提交的相同 bytes** 完成上述自動、硬體與真人判讀並全部 PASS，方可準備 commit；任一項 Fail 或 Incomplete 直接退回 Developer。

---

## 3. 測項規格（Test Cases）

### `M7-T01` — M7 Hint Schema、版面色票與 `write_normal` 單次原子合成

- **對應風險與依據**：`R1`；[`display_spec.md` §7.2, §7.5](../display_spec.md#72-版面色彩與圖示)、[`ch08_display_arbiter.md` §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)
- **層級**：Portable 自動測試（Renderer + Arbiter + 離線套件資產）
- **測試步驟與輸入**：
  1. 對 `Oled128Renderer.validate()` 分別傳入合法與非法之 `status.activity`、`main.dashboard`、`main.transcript`、`main.wake`、`fullscreen.animation` 及 `main.error`（含未知／多餘／缺漏欄位、`bool` 混充 `int`、對靜態活動設定非 `None` `icon_frame`、超出內建幀數索引、任意檔案路徑字串）。
  2. 渲染黑底預設活動（`IDLE`／`WAKE`／`LISTEN`／`READ`／`THINK`／`ANSWER`／`ERROR`）、深綠背景活動（`LOOK`、`TOOL`）與深黃背景活動（`INTERRUPT`），搭配能力啟用／停用組合；另渲染 `main.wake` 任一有效幀（來源 PNG `y=0..20` 含舊像素）。
  3. 驗證套件資源設定（如 `pyproject.toml` `package-data`）涵蓋 `assets/fonts/*`、`assets/icons/m7/*` 與 `assets/animations/m7/**`，且全部從 Core 離線路徑載入。
  4. 呼叫 `DisplayArbiter.write_normal(state_hint=..., main_hint=...)` 測試：(a) 無 Fullscreen 時同時更新狀態與 Main；(b) 其中一個 hint 非法；(c) `main_hint=None`；(d) Fullscreen active 期間呼叫後再 `release_fullscreen`。
- **PASS 判定條件**：
  - 非法 template、欄位、型別、任意路徑、靜態活動帶 `icon_frame` 或越界索引（合法範圍：`SI-03／05` `0..4`、`SI-06` `0..7`、`wake` `0..11`、`boot` `0..13`、`shutdown` `0..20`、`volume_pct` `0..100 | None`）一律 raise `DisplayHintError`。
  - Normal 畫面滿足 StatusBar `(0,0,128,20)`、`y=20` 分隔線 `#30343A`、Main `(0,21,128,107)`；左圖示 `(4,4,12,12)`、12 px Medium 文案自 `(20,2)` 起對應 `SI-01..SI-10`；右側三個 16×16 靜態能力圖示位於 `(70,2)`、`(89,2)`、`(108,2)`。
  - 色票精確對應 RGB565 量化值：一般黑底 `#000000` 配 `#2E89FF`（啟用）／`#8A2D35`（停用）；`LOOK` 與 `TOOL` 整條 `#14563E` 配 `#E9FFF2` 文字／左圖示；`INTERRUPT` 整條 `#8B671F` 配 `#FFF5D8` 文字／左圖示；彩色背景期間能力圖示為亮白（啟用）與 38% 亮白疊合當前背景色（停用），回到黑底活動立即恢復藍／暗紅。
  - `main.wake` 只取來源圖幀 `y=21..127` 寫入 Main，`y=0..20` StatusBar 與分隔線不被舊版圖素覆蓋。
  - `write_normal` 在任一 hint 非法時保持原 `state` slot 與 `main` 不變且 `device.show()` 為 `0` 次；兩者合法且無 Fullscreen 時只觸發**恰好 1 次** `render()`／`show()`；Fullscreen active 時更新兩者 backing model 但 `show()` 為 `0` 次，待 `release_fullscreen` 時單次 flush 最新組合。

---

### `M7-T02` — 權威活動投影、Freshness、單回合雙色對話與隱私邊界

- **對應風險與依據**：`R2`；[`display_spec.md` §7.3](../display_spec.md#73-權威活動投影與-main)、[`ch08_display_arbiter.md` §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)
- **層級**：Portable 自動整合測試（SM 只讀投影／observer + Presenter + Renderer）
- **測試步驟與輸入**：
  1. 驗證 RM startup capability snapshot（`tool`、`listen && speak`、`look`）注入前後行為，以及後續發生 error／recovery 時能力圖示是否變動。
  2. 依序驅動權威情境：`IDLE`（含 `VolumeControl` 實值 `0..100`／未知 `None`，與 MQTT `connected／disconnected／disabled` 變更）→ `WAKE` → `PERCEPTION`（分別覆蓋 `listen`、`read`、`look` 含中間 observation）→ `THINK`（及 streaming speak 開始瞬間）→ `ACTION speak`、`ACTION tool` primary（含安全結果 vs raw tool arguments）與 `tool_feedback` speech → `ACTION rest` → 真正進 `IDLE`，以及 `ERROR`（覆蓋 `AUDIO_*`、`ASR_*`、`LLM_*`、`TTS_*`、`BUTTON_*／GPIO_*` 與其他／未知 fault code）。
  3. 注入過期 session／turn 事件、超過 6 個可見行的多段輸入／回答、超過 512 個可見 grapheme clusters 的長文、行尾遇到句末標點（如 `。！？，、`）、字型缺字（如罕見未收錄碼位）、空白或 sanitization 後為空的片段，以及第二輪新對話。
  4. 以 `SET-SHOW-SESSION-CONTENT=false` 啟動並重跑完整對話與 `ERROR` 路徑。
- **PASS 判定條件**：
  - 未取得 startup capability snapshot 前 Normal 不搶先露出未定能力；注入後固定反映 startup snapshot，error／recovery 不改動能力圖示。過期 session／turn 資料完全丟棄，不改變或清空當前畫面。
  - 各情境精確呈現：
    - `IDLE`：`SI-01 待命`（黑底），清除對話，Main 僅於 `y=105` 顯示 `音量 0–100%`（或 `音量 --`）與 `訊息 已連／未連／未啟`，只在來源實值改變時刷新。
    - `WAKE`：`SI-02 準備中`（黑底）+ `main.wake`，清除待命 footer 與上一輪文字。
    - `PERCEPTION`：`SI-03 聆聽`／`SI-04 讀取`（黑底）、`SI-05 觀看`（深綠底）；已接受輸入以淡藍 `#74BEFF` 靠右顯示；`look` 中間 observation 不顯示；絕不出現 `輸入中` 或 `查看中`。
    - `THINK`：`SI-06 思考中`（黑底），保留本輪對話不重複追加輸入；streaming speak 實際開始時立即切換為 `SI-07 回答`。
    - `ACTION speak`／`tool_feedback`：`SI-07 回答`（黑底），追加已驗證回答（白色 `#FFFFFF` 靠左，無 `說話：` 前綴）。
    - `ACTION tool` primary：`SI-08 工具`（深綠底），保留本輪對話，僅追加安全且具使用者意義的結果；絕不顯示 raw arguments、`傳送中` 或未證實外部成功。
    - `ACTION rest`：維持上一個可見活動與 Main，直到真正進 `IDLE` 才清除。
    - `ERROR`：`SI-10 錯誤`（黑底、三角驚嘆號圖示 + `錯誤` 文案），Main 取代為安全中文摘要（`音訊暫不可用`、`語音辨識未完成`、`思考未完成`、`語音輸出未完成`、`輸入暫不可用`，其他／無對應 code 一律 `操作未完成`），不含 exception／traceback。
  - 排版與邊界：對話僅保留目前一輪（Presenter 最多保留 512 個可見 grapheme clusters）；超過 `(4,24,120,100)` 六行（12 px Regular、16 px 行高）時最舊行向上移出、不縮字級；依實際 glyph pixel width 換行且句末標點不單獨落於新行首；缺 glyph 逐字替換為 `□` 且不中斷渲染；空白／sanitization 後為空字串不新增段落、也不清除本輪已接受段落。
  - `SET-SHOW-SESSION-CONTENT=false` 時隱藏全部本輪輸入、回答、工具結果且不觸發打字機更新，但 StatusBar、IDLE footer、WAKE 場景、Fullscreen 與安全 ERROR 摘要照常運作，session 狀態與 exit code 不變。

---

### `M7-T03` — 可取消打字機揭露、步幅合併與非阻擋收斂

- **對應風險與依據**：`R3`；[`display_spec.md` §7.4](../display_spec.md#74-打字機效果)、[`ch08_display_arbiter.md` §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)
- **層級**：Portable 自動測試（可控時鐘／event loop Presenter 測試）
- **測試步驟與輸入**：
  1. 輸入含組合字元（base + combining mark）與中英混排之已驗證新段落（分別測試短句 `N <= 20` 與長句 `N > 20` clusters），觀察每 120 ms tick 的揭露進度與總更新次數。
  2. 測試串流與修正情境：(a) 同一回答揭露途中追加新驗證 fragment；(b) 前一段未播完即收到新角色／新段落；(c) 權威內容被修正且不再以原已顯示前綴開頭。
  3. 模擬慢速刷新／高負載（單次 tick 延遲跨越多個 120 ms 區間），同時驗證 Speak dispatch 與 SM transition 時間點。
  4. 在揭露進行中分別觸發：接受 `INTERRUPT`、進 `IDLE`、進 `ERROR`、`Fullscreen` 取得與釋放、session／turn 失效、`Display stop` 及 `shutdown`。
- **PASS 判定條件**：
  - 僅對新增已驗證本輪對話文字套用；每次推進 `max(1, ceil(N / 20))` 個可見 grapheme cluster（絕不拆開組合字元），單段最多 20 次更新、約 2.4 秒內完成；可見文字未變時不重複 flush。
  - 同段追加新 fragment 時保留已顯示前綴不重播，僅對新 suffix 重算步幅；新段落／新角色到來時先立即補齊前段全文再開始揭露新段；非前綴之權威修正直接以修正後安全全文取代，不動畫錯誤前綴。
  - Presenter 不等待也不阻擋 Speak、TTS、ASR、tool 或 SM transition；落後多個週期時直接合併逾期步數並只提交最新可見前綴，無待播 frame queue 累積。
  - 取消語意精確收斂：
    - 接受 `INTERRUPT`：立即取消 task，StatusBar 轉 `SI-09 終止中`（深黃底），Main **保留當下已揭露前綴**且不再推進（不顯示 `已中止`）。
    - `IDLE`／`ERROR`：立即取消 task，分別清除為待命 footer 或取代為安全錯誤摘要。
    - `Fullscreen` active：立即停止 tick 且不 flush；`release_fullscreen` 後只一次呈現最新安全全文，不重播舊動畫。
    - Session／turn 失效、`Display stop` 或 `shutdown`：立即取消並 await task 收斂，無殘留 timer 或 stop 後寫入。

---

### `M7-T04` — 六組動畫、缺件 Fallback、60 秒 IDLE Blank 與故障降級

- **對應風險與依據**：`R4`；[`display_spec.md` §7.5](../display_spec.md#75-動畫資產ownership-與-oled-保護)、[`ch08_display_arbiter.md` §8–9, §12](../implement/ch08_display_arbiter.md#12-m7-display-ux-增量)、[`M7.md` §9.4](../milestones/M7.md)
- **層級**：Portable 自動測試（Lifecycle、StatusBar／Session 動畫 timer、Arbiter 與故障注入）
- **測試步驟與輸入**：
  1. 驅動 `app.lifecycle.boot`（14 幀 ~1.87s）與 `app.lifecycle.shutdown`（21 幀 ~2.92s），驗證 App ready 與 reverse-stop 非阻擋、幀延遲跳過、取消／異常 `finally` release，以及跨 owner（`boot`、`idle`、`shutdown`）同時 `request_fullscreen` 的競爭行為。
  2. 驅動 `WAKE` Main（12 幀 ~996ms 循環）與左側狀態小動畫 `SI-03`（5 幀 ~1.08s）、`SI-05`（5 幀 ~1.26s）、`SI-06`（8 幀 ~1.38s），並驗證其餘七個 SI 與右側能力圖示保持靜態；接著模擬動畫幀缺件（缺後續幀、連 `wake/frame_00.png` 亦缺、缺 boot／shutdown 幀）。
  3. 驅動真正進 `IDLE` 停留滿 60 秒無對話轉移，期間觸發 `VolumeControl` 與 MQTT 狀態變更，隨後觸發 `WAKE` 喚醒。
  4. 分別注入 Renderer／HAL runtime exception 與 `NullDisplay`，並執行多輪對話 + `stop()`／`shutdown`。
- **PASS 判定條件**：
  - Boot 不延後 App ready 且結束／失敗必透過 `finally` 釋放 Fullscreen；Shutdown 不為播完動畫無限延後 reverse-stop，取消／缺件／失敗立即回退 `fullscreen.blank`，`Arbiter.stop()` 後最終裝置呈現全黑 frame。不同 Fullscreen owner 競爭一律回傳 `False`，不排隊也不搶占。
  - `WAKE` 動畫與音訊／對話啟動並行，離開 `WAKE` 立即停止；缺後續幀時退回靜態 `frame_00.png`，若首幀亦缺則 Main 全黑但 StatusBar 仍顯示 `SI-02 準備中`。
  - `SI-03／05／06` 不取 Fullscreen owner，更新時不移動 StatusBar 文字或 Main，離開對應活動、接受 interrupt、Fullscreen active 或 Display stop 時立即停止；缺件時 `SI-03／05` 退回對應 `status_*.png`、`SI-06` 退回 `frame_00.png`。
  - 進 `IDLE` 滿 60 秒無對話 state transition 時，`app.lifecycle.idle` 取得 `fullscreen.blank` 使畫面全黑；期間音量／MQTT 變化僅更新 Normal backing model、**不喚亮畫面**；收到 `WAKE` 時**先寫入最新 `WAKE` Normal model 再 `release_fullscreen("app.lifecycle.idle")`**，單次 flush 直接顯示 `WAKE`，不閃現舊 `IDLE` footer。
  - Renderer／HAL 拋出例外時鎖定 `_rendering_enabled=False` 並記錄單次 `DISPLAY_RENDER_DISABLED`，與 `NullDisplay` 相同皆維持 backing model／ownership、不發 `ErrorOccurred`、不進 SM `ERROR`、不改變既有 exit code；重複回合與 `stop()` 後所有動畫／idle／typewriter background tasks 數量為 `0`。

---

### `M7-T05` — Raspberry Pi 5 + SSD1351 實機整合與真人視覺判讀

- **對應風險與依據**：`R5`；[`display_spec.md` §7.5](../display_spec.md#75-動畫資產ownership-與-oled-保護)、[`M7.md` §9.4](../milestones/M7.md)
- **層級**：Raspberry Pi 5 `-m rpi` 硬體整合測試 + SSD1351 真人視覺判讀（`tests/milestones/test_m7_display_ux.py`）
- **測試步驟**：
  1. 在連接實體 SSD1351（128×128 RGB565 SPI）的 Raspberry Pi 5 上，對待提交相同工作樹執行：
     - `python3 -m pytest -v --timeout=60`
     - `python3 -m pytest -v -m rpi --timeout=120 tests/milestones/test_m7_display_ux.py`
  2. 實機測試腳本涵蓋真實 SPI 驅動下之 Boot → IDLE（含音量／MQTT）→ WAKE → LISTEN／READ／LOOK／THINK（含串流打字機 + `SI-03／05／06` 動畫，實機流程明確展示 `READ`／`SI-04`）→ ANSWER／TOOL → INTERRUPT → ERROR → IDLE 60 秒全黑保護與 WAKE 喚回 → Graceful Shutdown 完整流程；真人判讀前，另以真實 `Oled128Renderer → DisplayArbiter → SSD1351` SPI（透過兩組 startup snapshot 或測試專用固定 `status.activity` hint，不在單一產品 session 中把 startup capability 當成動態健康狀態）在黑、深綠、深黃三種 StatusBar 背景各展示三個能力圖示（工具／語音／視覺）全啟用及全停用共六個畫面，量測單次提交耗時、段落揭露完成時間上界與收斂狀態，並由測試者於實體 OLED 完成下列四項真人判讀。
- **PASS 判定條件**：
  - **自動硬體斷言**：全套 portable 與 `-m rpi` 測試全數通過；真實 SPI 下打字機與動畫遇 ~66 ms `show()` 耗時能正確合併逾期步數（單段揭露維持於有界時間內完成、不堆積 frame queue、不阻擋主流程），結束後殘留 task 數為 `0`，process exit code 正常。
  - **SSD1351 真人視覺判讀（四項皆須為 `PASS`；只有測試者實際看過 `SI-01..SI-10` 與上述六個能力畫面，才可記錄 `HV-01`／`HV-02` `PASS`）**：
    1. `HV-01 圖示與小動畫穩定度`（前置：實機已展示全部 `SI-01..SI-10` 含 `READ`／`SI-04`）：`SI-01..SI-10` 12×12 圖示（含 `SI-04` 讀取與 `SI-10` 三角驚嘆號）人眼清晰可辨；`SI-03` 音波、`SI-05` 眼珠、`SI-06` 單色沙漏翻轉流暢，且狀態文字與 Main 區域無抖動或殘影。
    2. `HV-02 能力圖示與深色背景對比`（前置：實機已展示黑、深綠、深黃三種背景之全啟用與全停用共六個能力畫面）：黑底（藍 `#2E89FF` vs 暗紅 `#8A2D35`）以及深綠 `#14563E`／深黃 `#8B671F` StatusBar（亮白啟用 vs 38% 亮白疊底停用）下，三個 16×16 能力圖示的啟用／停用狀態均可清楚分辨。
    3. `HV-03 雙色對話、切圖與閃爍控制`：輸入淡藍靠右、回答白色靠左、12 px 六行上捲可讀；打字機揭露、`WAKE` Gondola（廂型纜車，上方無舊版 StatusBar 像素殘留）、`Boot` 與 `Shutdown` 播放無干擾閱讀的全畫面閃爍或撕裂。
    4. `HV-04 長時間顯示、60 秒待機與關機全黑`：連續顯示與多輪切換後無異常殘留；IDLE 滿 60 秒實體 OLED 完全全黑（背景更新音量／MQTT 不亮屏），WAKE 喚回直接進入準備中畫面無舊頁閃現；Graceful Shutdown 結束後實體 OLED 完全全黑。

---

## 4. Verify 正式紀錄

### 4.1 首輪 Verify — FAIL

- **日期與目標** — 2026-11-28，Raspberry Pi 5，`aarch64`，Linux `6.12.47+rpt-rpi-2712`，CPython `3.13.5`，SSD1351 SPI0.0 4 MHz。
- **候選內容** — Base `85e8d89d9ccc1a6c41102b888dcbc3c8af3d3610`，未提交工作樹，Pi checkout `~/m7-verify-20261128/repo`。Tester 在寫入本紀錄前，對 Git 列出的追蹤檔與未忽略的新檔執行一次唯讀 `rsync` checksum dry-run，排除 Developer 狀態紀錄，結果無內容差異。
- **Tester run** — Pi `~/m7-verify-20261128/verification/m7-tester-20261128-qxR6TE/`。既有 M7 portable suite 在工作站 12 passed，Pi 重跑 12 passed、1 deselected、exit 0（3.95 秒）。Pi 命令為 `timeout 95s python -m pytest -v --timeout=60 -m 'not rpi' -p no:cacheprovider -o addopts= tests/milestones/test_m7_display_ux.py`。執行環境與輸出見 `run-meta.txt` 與 `portable.log`。
- **Developer 原始證據** — Tester 讀取 Pi `~/m7-verify-20261128/portable-applicable.log`（2,061 passed、36 deselected）與 `m7-t05-verify.log`（1 passed、12 deselected、102.75 秒）。實機日誌記錄 181 次 SPI `show()`、平均 65.89 ms、最大 65.98 ms、打字機揭露 2.06 秒。USER 實體判讀 `HV-01`、`HV-02`、`HV-03`、`HV-04` 均為 PASS，採用 Developer 交付中記錄的同次 OLED 判讀。[Developer 交付紀錄](../status/development.md)

| Test ID | 判定 | 依據 |
| :--- | :--- | :--- |
| `M7-T01` | PASS | Pi portable 驗證 schema、版面、WAKE 裁切、素材與原子寫入。 |
| `M7-T02` | **FAIL** | Pi 同一 Session 的舊回合 `INTERRUPT` 重現下列 freshness 違規。 |
| `M7-T03` | PASS | Pi 既有 portable 測項通過，包含當前回合接受中斷後的揭露停止。過期中斷歸入 `M7-T02`。 |
| `M7-T04` | PASS | Pi portable 驗證動畫、缺件 fallback、IDLE blank 與顯示故障降級。 |
| `M7-T05` | PASS | Pi 原始硬體日誌及 USER 的四項實體視覺判讀。 |

#### M7-T02 — 過期回合的 INTERRUPT 改寫目前畫面

- **重現** — 使用實際 `SessionDisplay`、`DisplayArbiter` 與 `Oled128Renderer`，以 MockDisplay 接收畫面。依序送入同一 Session 的 WAKE、turn 1 LISTEN、turn 2 LISTEN，讓 turn 2 開始揭露已接受輸入，再向 `SessionDisplay.on_projection()` 送入同一 Session 的 turn 1 `INTERRUPT`。Pi 複驗命令為 `timeout 20s python <Tester run>/stale-interrupt-recheck.py`，exit 1。腳本與輸出 `stale-interrupt-recheck.log` 保存在 Tester run。
- **預期** — 維持 `LISTEN`，現行 Normal model 與 turn 2 打字機繼續運作。
- **實際** — `LISTEN → INTERRUPT`，Normal model 改變，turn 2 打字機 task 從 1 個變為 0 個。對照組使用 turn 2 的有效 `INTERRUPT`，如預期切換畫面並停止揭露。
- **修正與複驗** — 讓 `INTERRUPT` 在改寫畫面或取消揭露前檢查目前 turn，並驗證同一 Session 的舊回合中斷保持目前畫面與揭露，當前回合中斷維持既有行為。[SessionDisplay.on_projection](../../src/sbd/core/display/session.py#L299)

**Disposition — M7 Verify FAIL。** 下一步由 Developer 修正後交回 Pi Verify，由 Designer 更新 `docs/status/current.md` 路由。

### 4.2 修正版 Verify — PASS

- **候選與目標** — 2026-11-28，base `85e8d89d9ccc1a6c41102b888dcbc3c8af3d3610` 上的 M7 修正版未提交工作樹，Pi checkout `~/m7-verify-20261128/repo`。Tester 於複驗前以唯讀 `rsync` checksum dry-run 比對 Git 列出的追蹤檔及未忽略新檔，排除 Developer 狀態紀錄，結果無內容差異。環境為 Raspberry Pi 5（`aarch64`）、Linux `6.12.47+rpt-rpi-2712`、CPython `3.13.5`、SSD1351 SPI0.0 4 MHz。
- **原缺陷複驗（`M7-T02`）** — 以首輪同一支重現腳本執行修正版，exit 0。第 2 回合收到同一 Session 的第 1 回合 `INTERRUPT` 時，維持 `LISTEN`、Normal model 無變動、打字機 task 維持 1 個。有效的第 2 回合 `INTERRUPT` 正常切換為 `INTERRUPT`，打字機 task 降至 0 個。新增回歸測試亦通過，確認過期 `INTERRUPT`／`ERROR` 未提交新畫面、目前輸入繼續揭露，且有效 `INTERRUPT` 保留已揭露前綴。見 `stale-interrupt.log`、`m7-t02.log`。
- **自動測試（`M7-T01`–`M7-T04`）** — 工作站 M7 portable 13 passed、1 deselected。Pi `compileall` exit 0，完整適用 portable suite 2,062 passed、36 deselected、exit 0（59.84 秒）。Pi 指令、起訖與輸出見 `compileall.log`、`portable.log`。
- **SSD1351（`M7-T05`）** — Pi 自動實機測試 1 passed、13 deselected、exit 0（102.21 秒）。181 次實際 SPI `show()`，平均 65.90 ms、最大 65.98 ms，打字機揭露 2.06 秒。待機黑屏、背景更新不亮屏、WAKE 單次刷新及關機收斂皆通過。見 `m7-t05.log`。真人判讀採用 USER 已在 SSD1351 完成的 `HV-01`–`HV-04` PASS，修正前後的版面及素材相同。
- **原始證據** — Pi `~/m7-verify-20261128/verification/m7-tester-fix1-20261128-5bawv2/`，環境記錄見 `run-meta.txt`。初次 portable 嘗試將實機專用的 `SBD_M7_RPI_CONFIG` 帶入一般測試，造成 21 項失敗，保留於同層 `m7-tester-fix1-20261128-GNl7Ku/portable.log`。正式複驗將此環境變數限定於 SSD1351 指令。

**Disposition — M7 Verify PASS（`M7-T01`–`M7-T05`）。** 下一步由 Designer 更新 `docs/status/current.md` 並路由至 Git 提交審批。
