# Reviewer 3 frozen pre-submission report

## Review setup

- **Reviewer label** Reviewer 3
- **Frozen emphasis** Figures and captions, structure and readability, terminology consistency, abstract to body consistency, target-journal alignment, and accessibility for nonspecialist readers
- **Input scope** Full manuscript v7 plus the three specified result reports, the specified frozen protocol and verification JSON files, claim verification, and Figures 7 to 11
- **Assessment boundary** Simulation-only. There is no measured validation and no qualified CST external validation. Neither analytic echo generator is treated as physical truth.
- **Visible evidence base** `docs/论文初稿-EMVision-2026-08-24.md`, `docs/研究推进-适配差距分解结果-2026-08-29.md`, `docs/研究推进-跨生成器压力测试结果-2026-08-29.md`, `docs/研究推进-跨生成器参数敏感性结果-2026-08-29.md`, the specified protocol and verification JSON files, and `docs/figures/fig7` through `fig11` in PNG, PDF, and SVG form
- **Missing materials affecting confidence** A typeset journal proof, journal author instructions, verified reference records, source data beyond the frozen summaries, measured radar data, and qualified full-wave external validation were not part of the packet. Formal compliance with the target journal and final print-scale typography are therefore not assessable.
- **Isolation statement** This report was produced independently from the immutable packet and the fixed Reviewer 3 emphasis. No other reviewer report, concern ledger, or synthesis was read or used.
- **Frozen status** Final. This report must not be edited after comparison with other reviewer reports.

## Overall assessment

The manuscript has become unusually transparent about what its simulations do and do not establish. The withdrawal of unsupported CST claims, explicit separation of the FDTD, PO, HRRP, and rotor-classification branches, frozen negative controls, paired random seeds, and independent result replay all improve credibility. The strongest publishable contribution is no longer a claim that plasma attenuation simply reduces recognition. It is the simulation-diagnostic framework that separates channel mismatch, generator mismatch, and parameter shift while reporting an empirical learnability margin against conservative controls.

The present draft does not yet communicate that contribution with the same rigor used to compute it. The central five-arm protocol is compressed into prose, a key figure places unlike estimands under a decomposition title, the abstract changes from accuracy to Macro-F1 differences without saying so, and the novelty claim is not positioned against relevant adaptation and synthetic-data validation literature. Eleven figures and several only loosely coupled computational branches make the main argument difficult to find. These are substantive submission-readiness problems even though the frozen numerical checks pass.

## Who would be interested in the results, and why

Readers working on radar target recognition, micro-Doppler simulation, synthetic-data domain shift, electromagnetic propagation modelling, and validation of simulation-trained classifiers could value the paired decomposition protocol. The work may also interest researchers who need to distinguish model-internal consistency from physical validation. Interest outside those groups is currently limited because the paper does not yet translate its diagnostic quantities into a compact, general workflow that a nonspecialist can understand or reuse.

## Major strengths

1. The manuscript consistently labels the study as simulation-only and explicitly rejects extrapolation to naturally formed low-speed UAV plasma sheaths or real radar performance.
2. The main adaptation and cross-generator results are tied to frozen protocols, shared test realizations, negative controls, six declared synthetic seeds, and independent verification summaries.
3. The paper distinguishes conditional retraining from fixed-model testing and separates channel, parameter, and generator mismatch. This is more informative than reporting a single within-condition recognition rate.
4. Figures 7 to 11 use uncertainty intervals and the manuscript repeatedly explains that the intervals describe seed variation rather than physical uncertainty.
5. The discussion reports failed or withdrawn evidence, including the unqualified CST comparison and nonconverged FDTD deep-null claims, instead of concealing them.

## Major Concerns

### R3-M1 [writing-clarity]

- **Severity** Major
- **Blocking** No
- **Claim pointer** The principal method separates total sparse-test performance loss into channel mismatch, generator mismatch, and parameter shift, and supplements this decomposition with empirical learnability and augmentation recovery.
- **Evidence pointer** Manuscript Section 1.5, lines 62 to 66; Section 3.7, lines 138 to 146; Figures 7, 9, and 10
- **Concern** The manuscript does not give the central estimands a compact formal definition. Five training arms, several target domains, two generators, a conservative maximum baseline, empirical learnability, and an unclipped recovery ratio are introduced in dense prose. The term “全预言” appears before a clear reader-facing definition, and the relationship between the decomposition terms and the diagnostic terms is easy to misunderstand. A reader should not need to reconstruct the contrasts from multiple paragraphs and figures.
- **Why it matters** The adaptation-gap framework is the manuscript's main methodological extension. If readers cannot map each quantity to an explicit pair of training and testing conditions, the claimed innovation is neither readily evaluable nor reusable.
- **Resolution test** Add one formal equation block and one protocol table or schematic. For every arm, state the training generator, training channel, parameter range, label treatment, and shared sparse test set. Define each gap as an explicit paired Macro-F1 contrast. Define the conservative baseline, empirical learnability, and recovery ratio separately, with their interpretation and non-physical scope. A reader unfamiliar with the code should be able to reproduce the contrast map from the manuscript alone.

### R3-M2 [figures-and-tables]

- **Severity** Major
- **Blocking** No
- **Claim pointer** Figure 7 is presented as the primary adaptation-gap decomposition.
- **Evidence pointer** `docs/figures/fig7_adaptation_gap_primary.*`; manuscript Figure 7 caption, line 169; Section 3.7, line 140
- **Concern** Figure 7 places channel mismatch, parameter shift, empirical learnability, and the conservative baseline as four equivalent bars under a decomposition title. These quantities are not four additive components of one total. The conservative baseline is a Macro-F1 level, whereas the other displayed quantities are differences or margins. Empirical learnability is defined relative to the conservative baseline and is not another independent loss component. The axis wording “difference or baseline” acknowledges the mismatch but does not prevent the visual implication of a four-part decomposition.
- **Why it matters** Figure 7 is likely to become the visual summary of the claimed innovation. Mixing estimands in one undifferentiated bar chart can lead readers to infer an additive decomposition that the protocol does not define.
- **Resolution test** Redesign Figure 7 into clearly separated panels or visual groups. One panel should contain only additive or directly comparable gap terms. Another may show the oracle score, conservative baseline, and empirical learnability as linked levels or a bracketed difference. The caption must state which quantities add, which do not, and the units of every axis.

### R3-M3 [writing-clarity]

- **Severity** Major
- **Blocking** No
- **Claim pointer** The abstract reports 9.5 GHz retraining accuracy and then presents three MLP adaptation quantities and a cross-generator gap as the main evidence.
- **Evidence pointer** Abstract, line 9; Methods Section 1.5, line 64; Results Section 3.7, lines 140 to 144
- **Concern** The abstract moves from accuracy expressed in percent to Macro-F1 differences expressed as proportions without identifying the change of metric. It also gives 0.6577, 0.1783, and 0.6468 without immediately defining them as paired Macro-F1 contrasts or margins. A nonspecialist can reasonably read them as additional accuracies. The abstract also gives a confidence interval only for the generator gap, although the body reports intervals for all primary quantities.
- **Why it matters** The abstract is internally numerically consistent, but its metric transition obscures the meaning and comparability of the headline results. This weakens accurate indexing, editorial triage, and reader comprehension.
- **Resolution test** Name Macro-F1 before the first gap value, distinguish score levels from score differences, and use one precision policy. Either report the primary intervals consistently or explain why only the generator-gap interval is retained. A reader should be able to identify the outcome scale and estimand for every abstract number without consulting Section 3.7.

### R3-M4 [writing-clarity]

- **Severity** Major
- **Blocking** No
- **Claim pointer** The manuscript's main contribution is the adaptation and cross-generator diagnostic framework, while FDTD, PO, HRRP, layered propagation, and time-varying simulations provide bounded supporting analyses.
- **Evidence pointer** Title, line 1; Introduction, lines 15 to 19; model-relationship statement, lines 23 to 27; Results Sections 3.1 to 3.7, lines 74 to 146; Conclusion, lines 148 to 152
- **Concern** The strongest contribution is buried in the final methods subsection and the final results subsection. The title foregrounds plasma attenuation, protocol sensitivity, and numerical validation but does not signal cross-generator adaptation. Earlier sections devote substantial space to FDTD convergence, PO correction, HRRP, time variation, and three-dimensional static classification. The manuscript itself says these branches are not an end-to-end system. The resulting structure reads as several repaired studies joined together rather than one paper with supporting checks.
- **Why it matters** Editorial readers may miss the actual methodological contribution, while nonspecialists must hold several unrelated tasks and observables in memory before reaching the central result. The current architecture also makes eleven figures feel cumulative rather than selective.
- **Resolution test** Rebuild the paper around one explicit claim hierarchy. Introduce the adaptation and cross-generator question in the title, final paragraph of the Introduction, and opening Methods overview. Keep only analyses that directly support the claim in the main text. Move diagnostic FDTD, PO, HRRP, and extended sensitivity material to appendices or supplementary material unless each is connected by a stated evidentiary role. Every main-text figure should answer one declared research question.

### R3-M5 [novelty-significance]

- **Severity** Major
- **Blocking** Yes
- **Claim pointer** Reporting channel, generator, and parameter mismatch as separate error sources is described as the paper's main methodological extension beyond within-condition recognition scans.
- **Evidence pointer** Introduction, line 19; Results Section 3.7, line 146; references [15] to [19], lines 195 to 199
- **Concern** The manuscript does not establish how this decomposition differs from existing domain adaptation, synthetic-to-synthetic transfer, simulation-gap diagnostics, or micro-Doppler robustness studies. The cited adjacent work is explicitly used only as background, and no related-work passage identifies the nearest methodological comparator. The supplied packet therefore supports implementation novelty within this project, but not publication-level originality relative to prior literature.
- **Why it matters** The central case depends on the decomposition being more than a careful re-expression of standard source-target training comparisons. Without a nearest-work comparison, originality and scientific significance cannot be assessed from the manuscript.
- **Resolution test** Add a source-grounded related-work comparison covering the closest adaptation and simulation-gap methods. State what each comparator decomposes, which variables are paired, what controls it uses, and what the present method adds. Narrow the novelty claim if an equivalent decomposition already exists. This concern is resolved only when the distinction is supported by verified references rather than phrases such as “main extension” or an implicit first-use claim.

### R3-M6 [novelty-significance]

- **Severity** Major
- **Blocking** No
- **Claim pointer** The manuscript retains 《舰船电子工程》 as the target journal while rejecting the earlier premise of an established shipborne low-altitude defence blackout application.
- **Evidence pointer** Draft-status note, line 5; Introduction, line 17; Conclusion, lines 150 to 152
- **Concern** The honest withdrawal of the unsupported application premise improves scientific integrity, but it leaves the journal-audience rationale underdeveloped. The current paper does not explain why a reader focused on shipborne electronic systems should prioritize a hypothetical planar plasma layer and simulation-domain adaptation protocol. Formal journal fit cannot be assessed without the journal instructions, but the manuscript itself does not supply the missing relevance argument.
- **Why it matters** A technically sound simulation diagnostic can still be declined if its field relevance appears incidental. Reintroducing an unsupported shipborne scenario would be inappropriate, so the relevance must come from the general radar-simulation and robustness problem that the paper actually studies.
- **Resolution test** Add a concise and evidence-bounded audience statement explaining how the protocol applies to radar recognition simulations, propagation-induced domain shift, or validation practice relevant to the journal's readership. Do not claim a realized plasma device or natural UAV sheath. If that connection remains weak, reconsider the target journal as a separate editorial decision.

## Minor Comments

### R3-m1 [writing-clarity]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** The same central concepts are described with “通道适配差距”, “信道适配差距”, “跨信道差距”, “参数分布差距”, “参数外推差距”, and “跨参数差距”.
- **Evidence pointer** Abstract, line 9; Introduction, line 19; Methods Section 1.5, line 64; Results Section 3.7, lines 140 to 142; Conclusion, line 150
- **Issue** Some variation reflects the within-generator and cross-generator protocols, but the manuscript does not state that distinction. Readers may treat the variants as different estimands or as uncontrolled terminology drift.
- **Resolution test** Create a terminology ledger with one Chinese name, symbol, and English equivalent for every metric. If “适配” and “跨” denote different protocols, define that difference once and use it consistently.

### R3-m2 [writing-clarity]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** Figures and central text use MLP, SVM, RF, HRRP, RCS, TMM, CPML, NFFF, Macro-F1, and oracle.
- **Evidence pointer** Abstract, line 9; Methods, lines 25 to 27 and 37 to 43; Results, lines 109 to 123 and 138 to 146; Figures 7 to 11
- **Issue** Several abbreviations and the nonstandard Chinese rendering “全预言” are not expanded or explained at first reader-facing use. The manuscript is accessible to a radar specialist but not to the nonspecialist readership invoked by a broad significance claim.
- **Resolution test** Expand each abbreviation at first use, define Macro-F1 in plain language, and replace or explicitly define “全预言” as a target-domain all-information diagnostic model. Avoid treating oracle as physical truth.

### R3-m3 [figures-and-tables]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** Figure captions should permit interpretation without searching the main text.
- **Evidence pointer** Figure 8 caption, line 171; Figure 9 caption, line 173; Figure 10 caption, line 175; corresponding figure files
- **Issue** Figure 8 does not state the number of seeds or identify the uncertainty interval. Figure 9 does not define the three paired contrasts or state in the manuscript caption that the intervals summarize six synthetic seeds. Figure 10 omits the seed count, interval definition, chance-reference line, and a concise definition of each arm. Information embedded in a figure is not a substitute for a self-contained caption.
- **Resolution test** Make captions 8 to 10 self-contained. State n, statistical unit, interval type, outcome, training and test conditions, line or marker encodings, and the simulation-only interpretation.

### R3-m4 [figures-and-tables]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** Figure 10 compares five categorical training protocols on the same sparse-generator test set.
- **Evidence pointer** `docs/figures/fig10_cross_generator_arms.*`; manuscript Figure 10 caption, line 175
- **Issue** Connecting categorical arms with lines can imply a continuous trajectory or ordered intervention. The final permuted-label arm is a negative control, not the next step after the sparse oracle, so the connecting segment is especially easy to misread.
- **Resolution test** Use unconnected points with intervals, grouped bars, or separate the negative control visually. If ordering is retained, state that the x-axis contains categorical training protocols and the lines do not represent interpolation.

### R3-m5 [statistical-rigor]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** All 30 configuration-seed generator-gap values are positive in the sparse-generator sensitivity analysis.
- **Evidence pointer** Abstract, line 9; Methods, line 66; Results, line 144; Figure 11 caption, line 177; cross-generator sensitivity result report
- **Issue** The wording correctly calls the analysis descriptive, but it does not tell readers that the five configurations reuse the six seed identities and a common comparator design. Thirty configuration-seed values should not be read as thirty independent experimental replications.
- **Resolution test** State the dependence structure explicitly wherever the 30 positive values are highlighted. Keep inference at the six-seed, per-configuration level and avoid pooled language suggesting an independent n of 30.

### R3-m6 [figures-and-tables]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** The manuscript reports central methods and results in four Markdown tables.
- **Evidence pointer** Lines 45 to 52, 82 to 89, 95 to 99, 115 to 121, and 129 to 134
- **Issue** The tables lack stable table numbers and descriptive titles. Phrases such as “上表” and “下表” will become unreliable after typesetting and make cross-reference checking difficult.
- **Resolution test** Number and title every table, add self-contained notes for n, metric, uncertainty, and protocol, and cite each by table number in the text.

### R3-m7 [writing-clarity]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** The manuscript is Chinese, while Figures 7 to 11 use English titles, axes, and legends.
- **Evidence pointer** Manuscript body and captions, lines 154 to 177; `docs/figures/fig7` through `fig11`
- **Issue** The mixed language may be acceptable under some journal styles, but no style decision is stated and several English figure terms do not map one-to-one to the varying Chinese metric names.
- **Resolution test** Follow the target journal's verified language policy and harmonize figure terminology with the manuscript ledger. If English figures are retained, provide consistent bilingual term mapping at first use.

### R3-m8 [claim-moderation]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** The profile effect is called “显著”, and the conclusion says conditional retraining and fixed-model performance can be “显著不同”.
- **Evidence pointer** Results Section 3.2, line 101; Conclusion, line 150; statistical statement, line 58
- **Issue** The manuscript says it did not make multiple prespecified significance findings. In Chinese scientific prose, “显著” can be read as a formal statistical claim even when the intended meaning is merely large or material.
- **Resolution test** Replace these instances with “明显”, “幅度较大”, or an explicit numerical contrast unless a corresponding hypothesis test is defined and reported.

### R3-m9 [reproducibility]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** The paper presents a reproducible simulation and verification workflow.
- **Evidence pointer** Validation Section 2, lines 68 to 72; verification summaries in the frozen packet; draft-status note, line 5
- **Issue** The manuscript names scripts and JSON artifacts but provides no submission-facing code and data availability statement, repository identifier, versioned release, or instructions for accessing the frozen evidence.
- **Resolution test** Add a code and data availability section that identifies the exact archived release, commit or DOI, included raw and derived files, environment information, and any exclusions. If public release is not yet available, state the concrete access boundary without implying availability.

### R3-m10 [writing-clarity]

- **Severity** Minor
- **Blocking** No
- **Claim pointer** The reference list supports the manuscript's background and novelty positioning.
- **Evidence pointer** References [18], [21], and [23] to [25], lines 198 and 201 to 205
- **Issue** Several records lack volume, issue, pages, complete author information, or stable publication details, and three records are explicitly marked incomplete. Reference accuracy was not established by the supplied packet.
- **Resolution test** Verify every reference against a primary bibliographic record, complete all fields in the target style, and remove draft placeholders before submission.

## Technical failings that need to be addressed before the case is established

R3-M5 is blocking. Publication-level originality of the adaptation and generator-gap decomposition is not established against the nearest methodological literature. R3-M1 through R3-M4 and R3-M6 are nonblocking Major Concerns that still require substantive revision before the manuscript is submission-ready.

## Assessment against Nature-style criteria

- **Originality** Promising at the project level, but not established relative to prior adaptation and synthetic-data validation methods. This is the principal blocking issue in this review.
- **Scientific importance** The work has clear field-local value as a simulation-diagnostic protocol. The supplied evidence does not support outstanding or broad scientific importance, and the paper appropriately avoids strong physical claims.
- **Interdisciplinary readership** Potentially relevant to simulation-based machine learning and model validation beyond radar, but the manuscript does not yet formulate the method at that transferable level.
- **Technical soundness** Internal protocol control, replay verification, negative controls, and claim moderation are strengths. Physical validity remains untested, and the manuscript states that boundary honestly. The present review does not treat lack of measurement as a hidden defect because the paper is explicitly simulation-only.
- **Readability for nonspecialists** Below submission standard for the central contribution. The dense protocol prose, terminology drift, mixed metrics in the abstract, and overextended paper architecture obscure an otherwise coherent methodological result.

## Recommendation posture

Promising but requires major revision. I would be supportive of submission to a specialized radar, electromagnetic simulation, or engineering-methods venue after the originality comparison, central protocol exposition, figure redesign, and manuscript restructuring are resolved. Fit to 《舰船电子工程》 is plausible but not demonstrated by the current audience framing, and formal compliance is not assessable from the supplied packet.

## Risk and unsupported claims

1. Publication-level novelty is not assessable until the nearest methodological literature is compared explicitly.
2. Broad real-world, deployment, shipborne, low-altitude UAV plasma, or measured radar-performance claims would be unsupported. The current manuscript mostly avoids them.
3. Figures 7 to 11 support simulation-seed uncertainty only. They do not display physical-model, numerical-discretization, device, or environmental uncertainty.
4. The five sparse-generator configurations do not span generator uncertainty and the 30 configuration-seed values are not 30 independent physical replications.
5. A matched sparse oracle near Macro-F1 of 1 supports learnability of that synthetic task only. It is not a physical or operational upper bound.
6. Formal target-journal formatting, language, length, and figure-count compliance cannot be assessed without the current author instructions and typeset proof.
