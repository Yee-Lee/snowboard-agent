# REQUEST-DISPLAY-POC-M7-PARTIAL-RETURN-002

- Date: 2026-11-04
- From: Core Designer; owner: Display POC team
- Status: OPEN — partial return requested
- Replaces the remaining work in `REQUEST-DISPLAY-POC-M7-UX-DISCOVERY-001`.
- Core decision: M6 is Accepted and Core has entered M7 Design. Core will finish Display UX design, implementation planning and product verification in the M7 flow.
- Return ID: use the already reserved `DELIVERY-DISPLAY-POC-M7-UX-DISCOVERY-001`; label it **partial / early return**.

## Request

Please return the M7 work that already exists, with its limits stated plainly. Stop the unfinished M7D1–M7D6 discovery plan after this handoff. Do not run new experiments, create new visual candidates, complete the original ten-item package, or claim M7 product acceptance for this return. Keep accepted M3/P4 work and evidence intact.

The local `display` worktree may be behind `origin/display`. Include the work in commits `4353fbc49a54494f05122a65cb6e05c5fe229f73` and `744a4adbacf02db661bfa6917d987f8c1def8b01`; report the exact source commit used for the return and any later relevant commit. Core has already read these two commits, so a concise locator and disposition is enough. No new digest or repeated transfer check is needed merely to summarize existing tracked content.

## Return only what Core needs to continue

1. **Existing artifacts:** point to the scenario/design notes, static sketches, theme-review runner, synthetic scenes/theme data, tests, and sanitized Pi/OLED review evidence. State which assets and code are reusable as design or review inputs and which are disposable prototypes. Do not copy large media or private raw logs into Git.
2. **Decision status:** separate USER-confirmed directions, POC proposals, superseded drafts and still-open choices. Call out the last valid state of the nine scenarios, StatusBar/Main/Fullscreen, auxiliary volume/connection/capability information, IDLE blank/OLED protection, animations and text effects. A short table is sufficient.
3. **Evidence and limits:** summarize the checks already performed, target/panel identity, observed OLED feedback and existing measurements with their locators. Explicitly state that the review runner's Pi playback is not Core integration or representative product-load verification. Do not infer CPU, memory, frame budget, lifetime or burn-in results that were not measured.
4. **Core contract gaps:** identify only concrete deltas needed to adopt the proposed UX, especially multi-source PERCEPTION icons, Tool versus Speak and interrupt StatusBar projection, input/reply color source, animation ownership/cancellation and IDLE blank recovery. For each, name the current Core contract and the smallest unresolved question; do not redesign the architecture in this return.
5. **Remaining work:** list what Core must decide or verify during M7 Design, Test Spec, Developer and Verify. Mark M7D1 incomplete and M7D2–M7D6 uncompleted where accurate. No new POC gate or sign-off is required.

Deliver one concise document under the reserved return ID in the Display repo and provide its source commit and path to Core. Existing files remain the evidence locators; avoid a second narrative copy of the full discovery record. Documentation-only return work needs applicable workstation document checks. Any commit or push remains subject to the Display repo's USER approval rule.

This request transfers the unfinished discovery to Core M7. It authorizes this handoff document in the Display repository; it does not authorize Core to alter Display prototype code, operate the target Pi/OLED, or commit/push on the Display team's behalf.
