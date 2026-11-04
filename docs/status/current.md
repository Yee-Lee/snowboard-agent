# Current handoff

- Updated: 2026-11-04
- Writer: Designer only
- Current milestone: M6 Look
- Current stage: **M6 Look Verify PASS（Accepted）**。正式結果與 evidence locator 見 [`test_spec_M6.md` §5](../test_spec/test_spec_M6.md)。
- Next owner: USER（選擇下一個 milestone／工作項目）
- Verified candidate: `0f5185415019105c77bd9d876ed1b525ee7761a7`，Pi run `m6-formal-verify-20261104-01`。
- Previous accepted baseline: M5 MQTT `8a64165b142942219679960277e03989cc99657b`，證據見 [`test_spec_M5_mqtt.md` §9](../test_spec/test_spec_M5_mqtt.md)。

## Exact routing

| Owner | 下一步 | 最小讀取範圍 |
| :--- | :--- | :--- |
| USER | M6 已完成；選擇下一個 milestone 或交付動作 | [test_spec_M6.md §5](../test_spec/test_spec_M6.md) |

## Accepted candidate identity

- Candidate SHA: `0f5185415019105c77bd9d876ed1b525ee7761a7`
- Base SHA: `e4420e6a0ad13bcbd0a5d62c060f0b28ed8b0158`
- Protected content digest: `b96641a3fde89590ae2034c48fb6bd80cd31d3957be93ed6e7912e3124c0e2f8`
- Pi checkout: `~/m6-dev-20261101/repo`
- Product config: `~/m6-dev-20261101/product.local.yaml`
- Verify run: `~/m6-dev-20261101/verification/m6-formal-verify-20261104-01/`
- Result: direct V1/V2 fresh run `14 passed in 0.63s`；其餘未受自然回答修正影響的路徑依 USER 指示沿用已接受的同 bytes Pi 證據。
- Transfer boundary: 2026-11-04 對 candidate 變更的 26 個 protected files 執行 checksum dry-run，Pi checkout 無差異。
- Candidate 不可改寫；後續修正只能 append 新 commit。

## Scope boundary

M6 主線是 Camera → YOLO → 確定性結果整理 → 原 Conversation 接續回答；真相機、YOLO runtime
與 Audio／Gemma 在 Pi 共存須實測。成功空偵測與 capture／inference 失敗分開處理，只根據本次
提供的 facts 回答。VLM 兩段式描述是獨立、非阻擋 POC；Wake 與 read／Look 交錯不在本輪。

M6 已完成，照片、模型權重、原始結果與逐張判讀仍維持 private／Git ignored，不納入公開交付。
