# Current handoff

- Updated: 2026-12-09
- Writer: Designer only

## Beta-ext Voice R1

- Current milestone: **Beta-ext Voice R1（B+C Accepted）**
- Current stage: **Beta-ext Voice R1 Accepted（B+C）：工作站／Pi 各 99 passed，USER 完成 B+C 主輪與原聲復原。正式結果見 [Test Spec §5.5](../test_spec/test_spec_BETA.md#55-bc-verify--pass2026-12-07)。原聲仍為預設；USER 已指示本輪完成提交後關閉 Pi。Deploy 由 USER 在另一條線討論。**
- Next owner: USER（Voice R1 工作包結案；Deploy 另一線）
- Developer entry: **Closed（本工作包已通過 Verify；後續修正以新增量開啟）**。
- BETA baseline: **BETA Accepted（2026-12-06）**，正式 Verify 見 [`test_spec_BETA.md` §4.1](../test_spec/test_spec_BETA.md#41-beta-verify--pass2026-12-06)，Evidence Index 見 [`BETA.md` §5.3](../milestones/BETA.md#53-evidence-indexbeta-accepted--2026-12-06)。
- Entry baseline: M7 Display UX Accepted，Pi run `m7-tester-fix1-20261128-5bawv2`。正式結果見 [`test_spec_M7.md` §4.2](../test_spec/test_spec_M7.md#42-修正版-verify--pass)。
- Voice-only baseline: 原 ALPHA Accepted，沿用 [`M5-BASELINE-SELECTION-R1`](../milestones/M5.md#22-entry) 所記錄的基線。

## Exact routing

| Owner | 下一步 | 最小讀取範圍 |
| :--- | :--- | :--- |
| USER | Voice R1 已驗收；依 USER 指示完成本輪 Git 交付與 Pi 關機，Deploy 另線。 | [Test Spec §5.5](../test_spec/test_spec_BETA.md#55-bc-verify--pass2026-12-07)、[BETA §6.1](../milestones/BETA.md#61-beta-ext-voice-r1)、[Developer 結果](development.md) |

## Deploy 分線

- Stage：**Verify PASS**。`DEPLOY-T-001`–`DEPLOY-T-008` 結果見 [Deploy Test Spec §5](../test_spec/test_spec_DEPLOY.md#5-deploy-verify--pass2026-12-09)。
- Next owner：**USER**。依 Git 交付規則確認本輪已驗證的 Deploy 提交。
- Developer entry：**Closed**。App 螢幕保護動畫依 USER 指示留待後續工作。
- 最小讀取範圍：[Deploy 設計](../implement/deploy_management.md) · [Deploy Test Spec](../test_spec/test_spec_DEPLOY.md)

## Boundary

本線只處理 Voice R1，不變更 Deploy 服務或規劃。本輪 Git 交付遵循既有規則；未指定 push 或改動產品 current。

`BETA Accepted` 獨立記錄，不取代 `M7 Accepted` 或等同正式 GA 發行。已知限制與保留觀察見 [`BETA.md` §5.3](../milestones/BETA.md#53-evidence-indexbeta-accepted--2026-12-06)。
