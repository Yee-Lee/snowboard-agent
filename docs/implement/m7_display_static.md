# M7 Display 靜態畫面與資訊投影設計

狀態：**M7 Design selected，交 Test Spec**。D01–D09 保留探索過程，D10 是目前回合的觀看／工具／終止流程，D12 是選定的整條深色狀態欄，D13 是十種圖示與 SI-10，D14 是 SI-03／05 動態。配色看 [D12 色彩切換](m7_visuals/D12_full_dark_bar/m7_D12_color_transition.png)，圖示看 [D13 總覽](m7_visuals/D13_status_icon_scope/m7_D13_icon_catalog.png)，動作看 [D14 五幀對照](m7_visuals/D14_status_icon_motion/m7_D14_motion_contact.png)，流程看 [D10 觀看系列](m7_visuals/D10_full_sequence/m7_D10_look_flow.png)、[工具系列](m7_visuals/D10_full_sequence/m7_D10_tool_flow.png)與[終止系列](m7_visuals/D10_full_sequence/m7_D10_interrupt_flow.png)。選定產品行為已寫入 [`display_spec.md` §7](../display_spec.md#7-m7-選定的-display-ux)；本文件保存資料接線與視覺來源。字型仍用離線 Noto Sans TC。對話採輸入淡藍靠右、回答白色靠左；新增安全文字有打字機揭露。開關機與 WAKE Main 場景的逐格素材，以及 SI-03／05／06 動態圖示均在 Core。實體 OLED 的可讀性、色彩及更新成本由後續 Verify 判讀。

## 1. 產品價值與主要風險

128×128 OLED 的第一任務是讓使用者知道 App 正在準備、接收、思考或回覆，並辨識本回合內容。待命時三項系統資訊仍同時可見，但音量／連線只佔底部一行，能力在狀態列右側，Main 其餘空間留白。未知來源、過期 turn、raw tool arguments 或 exception detail 進畫面會誤導或洩漏；持續常亮與過度刷新會影響 OLED。設計只使用有權威來源的內容，並將刷新限制在狀態或實值變化。

## 2. 固定版面與元件

| 區域 | 128×128 logical 座標 | 畫面規則 |
| :--- | :--- | :--- |
| StatusBar | `(0,0,128,20)` | 左側常有 12×12 狀態圖示在 `(4,4)`，12 px Noto Sans TC Medium 具體工作名稱從 `x=20` 起。右側工具、語音、視覺能力圖示依序在 `(70,2)`、`(89,2)`、`(108,2)`，每個 16×16；`y=20` 1 px 分隔線。ACTION speak 與 tool feedback speech 顯示「回答」，只有 tool primary 操作中顯示「工具」；PERCEPTION look 顯示「觀看」。這些是 Display 文案，不新增 SM state。ERROR 必須顯示「錯誤」，不能被錯誤類別覆蓋 |
| Main idle | `(0,21,128,107)` | 中央留白，不顯示能力文字或圖示；`y=105` 的單行 footer 左側顯示音量、右側顯示訊息連線，12 px 文字、左右至少 4 px 安全邊距。能力不再重複成 Main 三列 |
| Main active | `(0,21,128,107)` | 不設第二條固定標頭或對話分隔線。主要內容使用 `(4,24,120,100)`，14 px 正文、20 px 行高、最多五行；只保存目前回合，新增內容進入底部，超出可見行數時舊行上移。輸入淡藍 `#74BEFF` 靠右，回答白色靠左。觀看／工具時 Main 保留原對話，不切換畫面，也不插入「查看中／工具執行中」提示。已取得的安全結果或實際回答才加入 Main |
| Fullscreen | `(0,0,128,128)` | 只供 boot、shutdown、idle blank 的互斥 owner；動畫圖形由視覺工作提供，正常畫面絕不從 Fullscreen 上透出 |

背景 `#000000`、主圖形與文字 `#FFFFFF`、StatusBar 分隔線 `#30343A`。右側能力圖示啟用用藍色 `#2E89FF`，停用用暗紅色 `#8A2D35`，不加斜線；暗紅在實體 OLED 的可辨識度須判讀。工具圖示參照 USER 提供的開口扳手輪廓重新畫成原創短柄扳手；在 16×16 原尺寸比單畫開口頭易辨識。十種左側產品狀態／活動圖示的 ID 見 §8：待命圓點、準備吊椅、聆聽麥克風、讀取訊息、觀看眼睛、思考沙漏、回答對話框、工具扳手、終止方框、錯誤警示。SI-10 選用 D13 的實心三角與鏤空驚嘆號。多來源接收沒有在目前產品流程使用，`ACTION rest` 只是內部 session 收尾；兩者不設專用圖示。僅 SI-03 聆聽、SI-05 觀看、SI-06 思考中使用 12×12 小動畫；其餘七種左側圖示保持靜態。SI-06 只用單一前景色，不用青色與陰影；WAKE 的 128×128 Main 吊椅場景動畫仍保留，SI-02 狀態列吊椅靜態。三個右側能力圖示均有藍色啟用與暗紅停用版本。Main 不設「語音輸入／訊息輸入／影像輸入」獨立標頭或工作短句；目前活動由 StatusBar 顯示，Main 只保留本輪內容。除已固定 Noto Sans TC 外不引入新字型。

USER 已選整條 StatusBar 隨活動改為深色背景，不保留右側黑底區。[D12 色彩切換](m7_visuals/D12_full_dark_bar/m7_D12_color_transition.png)將觀看／工具操作設為深綠 `#14563E`、淺色圖示／文字 `#E9FFF2`；已接受 interrupt 設為較亮的深黃 `#8B671F`、淺色圖示／文字 `#FFF5D8`。彩色背景期間右側能力圖示暫時反白：啟用為亮白、停用為同色 38% 不透明度，不加斜線；離開彩色活動後恢復黑底與原本藍色啟用／暗紅停用。其他 Normal 活動維持黑底白字。tool feedback 開始說話時綠色結束並切回黑底「回答」；look 結束進 THINK 時也切回黑底。這些顏色由權威 display projection 決定，不由任意 worker 直接上色；實際色值與停用辨識仍待 Pi／OLED 判讀。

### 待命資訊

| 位置 | 可見資訊 | 值和例外 |
| :--- | :--- | :--- |
| Main footer 左 | `音量 70%` | `0–100%` 的實際 VolumeControl 值；取不到時 `音量 --`，不猜測 |
| Main footer 右 | `訊息 已連／未連／未啟` | 只指 MQTT adaptor，不代表 Wi-Fi 或 Internet；policy 未啟用時顯示「未啟」。詳細語義在產品文案中固定，不以短詞猜測網路整體狀態 |
| StatusBar 右 | 工具、語音、視覺三個能力圖示 | 工具為短柄開口扳手；藍色表示啟用、暗紅表示停用，不加斜線。若能力 snapshot 尚未形成，保持 boot/Blank，不畫暫定能力 |

能力來自 RM startup snapshot，不宣稱代表後續每一刻的 backend 健康。若需要即時可用性，須另有權威 runtime source，M7 不自行推測。待命主區不顯示完整對話歷史、最近一句話或 raw 診斷。

## 3. 場景與內容更新

| 場景 | StatusBar／Main | 取代或清除 |
| :--- | :--- | :--- |
| startup ready → IDLE | `待命`＋右側能力圖示＋Main 底部音量／訊息連線 | startup snapshot 準備好後才揭露 Normal；音量／連線值變更時只更新差異。IDLE 重新進入時重讀最新值 |
| WAKE | StatusBar `準備中`＋左側吊椅圖示；Main 播放 Gemini 的準備場景動畫，不重複顯示「準備中」文字 | 進 WAKE 先清除待命 footer 與上一輪文字；此時尚未開始收音。動畫顯示時長跟隨實際 WAKE |
| PERCEPTION | 單一 look 的 StatusBar 為「觀看」；listen／read 分別為「聆聽／讀取」。Main 保留本輪對話，不新增工作提示；已接受的聆聽／讀取安全輸入以淡藍色加入 | 來源取 SM 本回合選定的單一 `selected_perceptions`。觀看的中間 observation 預設只供下一步推理，Main 保持原對話，最後由實際回答加入結果；過期結果不更動畫面。多來源未列入目前產品 profile |
| THINK | `思考中`＋Main 保留本輪已接受文字 | 沙漏動畫只更新左側圖示；不重複追加輸入，也不帶入上一輪文字 |
| ACTION：speak | StatusBar `回答`；Main 以白色加入實際準備交給 Speak 的文字，無「說話：」前綴 | 本輪內持續累積並向上捲動，真正回 IDLE 時清除；不可用 raw LLM output 代替已驗證 speech |
| ACTION：tool | StatusBar `工具`；Main 保留本輪對話，不新增執行提示；tool primary 完成後若開始語音 feedback，StatusBar 轉回 `回答` | 不顯示 tool arguments，也不把本地送出當成外部業務成功；有安全且對 USER 有意義的結果時，才以白色加入對話 |
| interrupt 已被 SM 接受 | StatusBar 黃底 `終止中`，Main 保留本輪對話直到收斂完成；這是 Display transient label，不新增 SM state | 真正回 IDLE 時清除本輪並切回待命；若進 ERROR 改錯誤畫面。單純觀察 `ButtonPressed`／`InterruptRequested` 不足以宣稱已接受 |
| ERROR／recovery | StatusBar `錯誤`；Main `錯誤`＋安全中文摘要 | 只在權威 `StateChanged(→ERROR)` 顯示；真正回 IDLE 時清除。若 ERROR 沒有對應 `ErrorOccurred`，顯示 `操作未完成` |

「回答／工具／觀看」是目前活動的顯示投影，不能只靠 `StateChanged` 推導：`ACTION` 還包含 `rest` 與 tool feedback，look 則是 `PERCEPTION`。投影應依 SM 已驗證的 `action_kind`、已選輸入來源與實際輸出階段更新。`ACTION rest`／post-action rest 不設新的產品文案或圖示；保留前一個可見狀態直到 SM 真正進 IDLE，屆時清除本輪。若 M4C streaming speak 在 THINK 內開始實際出聲，StatusBar 應在輸出開始時轉為「回答」，不能繼續顯示「思考中」；需要具 freshness 的輸出階段通知。這兩個邊界須在正式規格與 Pi 流程驗證前固定。

`SET-SHOW-SESSION-CONTENT=false` 時隱藏語音／訊息／影像輸入文字及 speak／tool／feedback 內容，但仍可顯示狀態、待命系統資訊和安全錯誤。任何空白或 sanitization 後為空的內容都不新增段落；過期 session／turn 不更新畫面，也不清掉較新的內容。FullScreen active 時 StatusBar／Main backing model 可更新但不得 flush；release 後只顯示最新一份。

正文按實際 glyph pixel width 換行；逗號、句號、問號等句末標點不得單獨落在新行開頭。新增內容超過五行時把最舊行移出視窗，保留最新內容；不動態縮小字級。單筆未完成內容超過視窗時可在末行使用省略號，不能保留已被取代的舊片段。

### Error 摘要

Error observer 只從已分類的 fault code 映射固定繁中短句，例如 audio→`音訊暫不可用`、asr→`語音辨識未完成`、llm→`思考未完成`、tts→`語音輸出未完成`、input→`輸入暫不可用`；其他或無前導 fault code 一律 `操作未完成`。不放 exception type、traceback、未處理外部文字或 internal prompt。Display 自己的 render／HAL failure 不使 session 進 ERROR，也不改 exit code。

## 4. OLED 保護與 Fullscreen ownership

真正進入 IDLE 且畫出 footer 後，60 秒無新的對話 state transition，lifecycle client 取得 `app.lifecycle.idle` 的 `fullscreen.blank`，令 OLED 全黑。期間音量／連線的 backing model 可更新，但不能因此喚亮；沒有新增 queue 或跨 owner preemption。WAKE 到來時先寫好最新 StatusBar／Main，再釋放 idle owner，避免短暫露出舊的待命畫面。shutdown 若發生於 idle blank，先由同一 lifecycle client 釋放 idle owner，再由 shutdown client 嘗試取得 Fullscreen；競爭拒絕仍不排隊。

Idle timer 在離開 IDLE、Display stop 或任務取消時必須取消。若 Fullscreen 取得失敗，不建立重試迴圈。NullDisplay 與 renderer failure 仍維持 model／owner 規則，但不阻擋 App。Arbiter stop 應留下實體黑畫面並清除 owner，不得為了 release 重繪舊 Normal。

## 5. Production 投影與工作包

| 資料 | 來源與時機 | M7 所需接線 |
| :--- | :--- | :--- |
| State／本回合內容 | 初始 `IDLE`、`StateChanged`、SM 已接受的 session／turn facts | SessionDisplay 使用只讀、具 freshness 的 SM display projection；不得依 raw Event Bus Fact 或 `_session` 私有欄位猜結果。可增加只讀 port，不變更 SM state 或 worker／tool／model 契約 |
| 已接受 interrupt | SM 開始 interrupt convergence 的控制流 | 提供 observer callback／只讀投影；Display 可暫用 `終止中`，不把任何 button signal 直接當成成功中斷 |
| 音量 | `core.audio.output` 的 VolumeControl | 同一個實際 output wrapper，讀當前百分比；不從 config 值假裝 runtime 實值 |
| 訊息連線 | MQTT policy 與 `MQTTClient.is_connected()` | 由 composition 注入同一 adaptor；只在待命可見時於 event loop 低頻讀取，值未變不 flush；不從 Paho thread 直接寫 Arbiter |
| 能力 | RM `capability_of(listen/read/look/speak/tool)` | RM startup 完成後一次送入 Display owner；現行 observer 啟動早於 capability map 完成，不可在 `StatusBar.start()` 查詢 |

Renderer 增加 `status.activity`、`main.dashboard`、`main.transcript`、`main.wake`、`fullscreen.animation`，並補齊安全 `main.error`；schema 見 Ch 8 §12。既有 `state` slot 承載具權威活動與能力 snapshot 的 `status.activity`，已接受 interrupt 才顯示 `終止中`。Presenter／SessionDisplay 管理打字機 task；Renderer 仍是純同步轉換。沿用 `DisplayHint → DisplayArbiter → RenderModel → Renderer → DisplayDevice`，StatusBar、SessionDisplay 與 lifecycle client 仍是既有三角色。Event Bus observer 必須捕捉 DisplayHint validation failure；render／HAL failure 依現行 non-blocking degradation。Main template 不引入 Progress UI。

`display_spec.md` §7 已固定產品行為；Tester 只對資料正確、隱私、追加／清除、逐字中止、idle blank 喚回及 OLED 可讀性等實際產品風險設計測項。不得新增行政證據或每次 run 的內容 digest。

## 6. 目前回合文字與活動切換：D10 系列

USER 已選擇「只保留目前這一輪，待命即清除」，並移除 Main 的對話分隔線。正式採 D09／D10 的 B 版：輸入淡藍 `#74BEFF` 靠右，回答／有意義的工具結果白色靠左；不畫氣泡背景或「說話：」前綴。D09 A 版只保留作比較舊稿。

D10 系列沿用原本亮綠／亮黃，只供流程判讀；正式配色看 D12。

[觀看系列](m7_visuals/D10_full_sequence/m7_D10_look_flow.png)從 IDLE、WAKE 開始，依現行 SM 的固定準備語句：USER「看看門口。」→ Speak 回答「我看一下。」→ `PERCEPTION look` 綠底「觀看」→ THINK → Speak 回答結果 → IDLE 清空。Main 在觀看期間保留本輪對話，不切頁、不加「查看中」行；視覺 observation 是下一步推理資料，預設不作另一則對話訊息。[工具系列](m7_visuals/D10_full_sequence/m7_D10_tool_flow.png)同樣從 IDLE、WAKE 開始，在 tool primary 期間綠底「工具」，tool feedback 語音開始時回黑底「回答」；只顯示安全、對 USER 有意義的結果，不把本地送出等同外部成功。[終止系列](m7_visuals/D10_full_sequence/m7_D10_interrupt_flow.png)在接受 interrupt 後轉黃底「終止中」，保留 Main 至真正回 IDLE 才清除。

本輪最多五行可見，新行加入底部，舊行向上移出；不循環跑馬燈，也不另做捲動位移動畫。THINK 只更新沙漏，不重複追加輸入。若本輪尚無可顯示內容，Main 可留白。`SET-SHOW-SESSION-CONTENT=false` 時不建立可顯示段落。正式 `display_spec.md` §7 允許 bounded current-turn transcript，但仍禁止完整跨回合歷史與 raw LLM/tool 資料。新增安全文字套用 §7.4 的打字機效果：120 ms 一步、最多 20 步，長文字每步揭露多個 cluster；離開有效回合、interrupt、ERROR、Fullscreen 或 stop 時取消，不能延後語音與主流程。Developer 必須實作 Presenter 計時與 Renderer transcript template；這不是僅靠現有 `main.text` 參數即可做到的效果。

## 7. StatusBar 圖示語意：D10 精簡版

[D13 最新圖示總表](m7_visuals/D13_status_icon_scope/m7_D13_icon_catalog.png)只保留目前產品會呈現的 Normal status label：`IDLE` 待命，`WAKE` 準備中，單一 `PERCEPTION` 的聆聽／讀取／觀看，`THINK` 思考中，`ACTION` 的回答／工具，已接受 interrupt 的終止中與 `ERROR` 錯誤。`ACTION rest` 是結束 session 的內部 worker，無專用顯示；目前產品不使用多來源接收，也無專用圖示。Boot、Shutdown 與 idle blank 為 Fullscreen，不顯示 StatusBar。七種左側圖示保持靜態；SI-03／05／06 在對應活動有效時才更新 12×12 小動畫。WAKE 的 Main 吊椅場景仍可播放，但 StatusBar 的 SI-02 為靜態。左側圖示在 `(4,4)`，文字從 `x=20` 起；右側三能力分別在 `(70,2)`、`(89,2)`、`(108,2)`，尺寸 16×16。

右側工具／語音／視覺圖示為本次啟動的能力 snapshot：一般黑底時藍色 `#2E89FF` 表示啟用、暗紅 `#8A2D35` 表示停用；深綠／深黃活動期間改為亮白／38% 亮白，結束後恢復原色，**不畫斜線**。能力圖示不表示目前正在執行；目前活動由左側與 StatusBar 背景表示。建議映射為工具=`capability_of("tool")`，語音=`capability_of("listen") && capability_of("speak")`，視覺=`capability_of("look")`。後續 backend recovery 不會改寫 startup snapshot；MQTT 連線另由待命 Main footer 表示。深色背景上的亮白／低亮度白是否足以區分能力，以及 12×12 狀態動畫辨識，須在 Pi 上判讀。

## 8. 左側狀態圖示 ID 與動態範圍

以下十個 ID 固定圖示語意與素材路徑，不新增 SM state。右側工具／語音／視覺是能力圖示，仍維持靜態啟用／停用樣式。僅 SI-03、SI-05、SI-06 的左側圖示播放小動畫；離開對應活動、已接受 interrupt、Fullscreen 覆蓋或 Display stop 時立即停止，缺幀時顯示同 ID 的靜態圖。小動畫以 12×12 原尺寸設計，避免高頻閃爍，最終幀數與節奏以 OLED 判讀調整。SI-06 每幀只用單一前景色，透明像素交由 Renderer 套用背景。

| ID | 圖示／顯示文案 | 呈現方式 | 生命週期 |
| :--- | :--- | :--- | :--- |
| `SI-01` | 圓點／待命 | 靜態空心圓 | 60 秒 idle blank 後不更新 |
| `SI-02` | 吊椅／準備中 | 靜態吊椅；Main 的 WAKE 場景另有動畫 | WAKE 期間保持同一圖示 |
| `SI-03` | 麥克風／聆聽 | 麥克風輪廓固定，左右兩側短音波由近往外擴散；D14 五幀候選 | listen active 期間低頻循環；停止收音即停止。音波只表示正在聆聽，不跟隨音量，也不表示已辨識到語音 |
| `SI-04` | 訊息／讀取 | 靜態訊息圖示 | read 期間保持同一圖示 |
| `SI-05` | 眼睛／觀看 | 眼睛輪廓固定，眼珠以中心→左→中心→右→中心各移一像素；D14 五幀候選 | look active 期間低頻循環；離開 look 立即停止 |
| `SI-06` | 沙漏／思考中 | 維持 D13 單色落沙與翻轉候選 | THINK 期間低頻循環；本輪不修改圖形或節奏 |
| `SI-07` | 對話框／回答 | 靜態對話框 | 實際 speak 期間保持；輸出結束後依權威活動切換 |
| `SI-08` | 扳手／工具 | 靜態扳手 | tool primary 期間保持；feedback speak 起改 `SI-07` |
| `SI-09` | 停止方框／終止中 | 靜態停止方框 | 已接受 interrupt 時顯示，直至 IDLE／ERROR |
| `SI-10` | 警示三角／錯誤 | 靜態實心三角、中央鏤空驚嘆號；選用 D13 | 進 ERROR 顯示，直至 recovery／shutdown |

此範圍把動畫留給收音、觀看與不定時長的思考提示，避免其餘狀態造成額外刷新。若三款動畫與真人可讀性或 SSD1351 更新成本衝突，先調整幀數／週期，不改動 ID 與狀態語意。
