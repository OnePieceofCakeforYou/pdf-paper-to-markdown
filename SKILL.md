---
name: pdf-paper-to-markdown
description: Convert academic PDFs or PDF-extracted drafts into Markdown packaged with the source PDF, naming both from the authoritative paper title. Use for translation, transcription, and PDF fidelity repairs involving prose, structure, source footnotes, equations, references, figures, and tables. The current assistant must write translations directly from the source without separate translation engines or services and restructure translated paper abstracts faithfully. Also extract and translate existing OpenReview discussions, reviews and author rebuttals (评审意见、作者答辩) into separate original and translated Markdown files. Use for abstract notes with a one-sentence overview and contributions grouped by type with section references, including “补充 abs 注释” and “总结摘要创新点” in existing Markdown. Use read-paper for other explanatory notes.
---

# PDF Paper To Markdown

For abstract contribution summaries, including “补充一下 abs 的注释” without a more specific topic, follow **Default Method Contribution Note** below, including on existing papers. For explanations of a specific term, passage or figure, use `$read-paper`. For combined requests, keep the overview and classified contributions in this skill’s format and apply `$read-paper` to the additional explanations. Source footnotes and publication notes follow their own rules below.

## Translation must be authored by the current assistant

For every translation or translation repair, read the source passage in context and personally write the target-language text in this conversation. This applies to every sentence, heading, caption, note, and appendix in translation scope, including intermediate drafts and revisions. This rule also applies to long papers and batches.

- Never run, install, download, or call a separate translator for the task. This includes local/offline models, desktop translation tools, other LLMs, online services, web translators, APIs, libraries and batch scripts. Do not use their output for suggestions, first drafts, fallback, rewriting, post-editing, or verification. Do not delegate translation. Do not reuse a cached machine translation. For existing machine-translated drafts, use the draft for structure and locating issues only. Translate affected passages afresh from the source PDF.
- Local tools may extract source text, perform source-language OCR, inspect layout, crop assets, move files, write assistant-authored strings verbatim, format, render and check results. They must not generate or substitute translated prose. Before invoking any helper, check what it actually does, including reused scripts from previous tasks.
- For large inputs work through complete sections in sequence. If a limit prevents completion, preserve verified progress, identify the untranslated sections and report the limitation. Never switch translation methods to meet a deadline or complete a batch.
- Track authorship in the temporary section ledger. Before delivery confirm that every translated section was authored directly from the source by the current assistant. Lint cannot establish authorship. If any outside translation was used, disclose the affected scope, discard that output and retranslate directly before marking it complete.

## OpenReview discussions and rebuttals

For extracting or translating an existing OpenReview discussion, review, author rebuttal or follow-up, read [the OpenReview submodule](references/openreview-rebuttal.md). By default deliver **both** the complete source Markdown (`<short-title>.Discussion.en.md` for English) and a separate, aligned Chinese translation (`<short-title>.Discussion.zh-CN.md`). Honor explicit scope and language requests. The helper `scripts/openreview_discussion.py` extracts originals and checks the pair. The current assistant writes the translation.

Apply this module only for discussion tasks. For discussion-only requests, use its source, folder, organization and QA rules in place of the PDF-specific workflow below. Keep the translation authorship and math rules. For combined requests, run both workflows in the same paper folder. Route requests to annotate an existing discussion to `$read-paper`. Drafting a new rebuttal is a separate writing task.

## Overview

Use this skill to turn an academic PDF paper into a faithful Markdown file in the requested language. For every new conversion, first determine the authoritative paper title, create a fresh folder named from that title, rename the source PDF from that title while moving it into the folder, and name the translated Markdown from the same title. During translation, automatically reorganize the abstract into the clear structure defined below without expanding its information scope. Prioritize source fidelity, readable Markdown structure, correct LaTeX, and predictable rendering in common Markdown previewers.

## Mandatory Per-Paper Output Folder

For every new conversion, determine the authoritative paper title before full-paper extraction, then create a new, non-existing folder based on that title. Move the source PDF into that folder; do not copy it or leave the source PDF at its original path. Use the moved PDF path for every later command.

Default package layout:

```text
<output-root>/<paper-title>/
├── <paper-title>.pdf
├── <paper-title>.<language>.md
└── assets/
    └── <paper-title>/
        ├── fig01.png
        ├── table01.png
        └── alg01.png
```

Run the bundled folder-preparation script before preflight:

```powershell
$paperTitle = "Exact Paper Title"
$package = python path/to/pdf-paper-to-markdown/scripts/prepare_paper_folder.py paper.pdf `
  --output-root . `
  --paper-title $paperTitle `
  --language zh-CN | ConvertFrom-Json
```

- Default the output root to the source PDF's parent unless the user specifies another location.
- Base the folder name, PDF basename, Markdown basename, and asset-folder name on the authoritative paper title, never on the source PDF stem, DOI, repository identifier, or download filename. Prefer the title printed on the first page; use PDF metadata only when it matches that printed title. If the title cannot be determined confidently, stop and ask the user before moving or renaming the PDF.
- Pass the confirmed title to `prepare_paper_folder.py` through the required `--paper-title` argument. The script applies the same sanitized title stem to the folder, PDF, Markdown, and asset folder; it replaces filesystem-invalid characters, truncates the name when required, and creates `<paper-title>-2`, `<paper-title>-3`, and so on rather than reusing or overwriting an existing folder.
- By default, name the moved PDF `<paper-title>.pdf` and the translation `<paper-title>.<language>.md`, such as `Exact Paper Title.pdf` and `Exact Paper Title.zh-CN.md`. Treat the language tag as a suffix, not as a replacement for the title-based basename. Honor `--markdown-name` only when the user explicitly requests a different Markdown filename.
- Treat moving and renaming the PDF as an intentional part of this skill. Report the new PDF and Markdown locations in the final response.
- Write the Markdown only to `$package.markdown`, and place final assets only under `$package.assets`.
- Do not create a second package when the user explicitly requests an in-place repair of an existing Markdown package. Keep that package's PDF, Markdown, and assets together. If the PDF is missing from the existing package, stop and ask whether it should be moved in.
- For an existing Markdown file, preserve the reader’s current view. Do not open, refocus, reload or navigate the editor for edits or verification. Prepare changes off-screen, recheck the latest contents for concurrent edits, and skip unchanged writes. Apply one minimal editor edit without moving the viewport, or commit the complete result once at the same path using a same-directory atomic replacement when supported. Never truncate the live file first or save partial drafts over it. Verify separately.

## Workflow

Use the following complete path for searchable PDFs; switch to OCR or manual reconstruction only when evidence requires it.

1. Identify the local PDF, authoritative first-page title, target language, output root, and whether this is a new conversion or in-place repair. For a new conversion, run `prepare_paper_folder.py --paper-title` as above and record the returned PDF, Markdown, and asset paths.
2. Run one batch preflight on the moved PDF:

```powershell
python path/to/pdf-paper-to-markdown/scripts/paper_preflight.py $package.pdf `
  --work-dir "$env:TEMP\paper-preflight" `
  --markdown $package.markdown
```

If the new Markdown does not exist and preflight rejects `--markdown`, omit that option initially. Write the final file only to `$package.markdown`.

3. Verify the **Publication Status Note** and look up the **First Author Homepage** for each paper. Record sources and lookup outcomes in the temporary ledger. From `raw.txt`, `layout.txt`, page metadata, caption coordinates, and `inventory.json`, build one ledger row per source heading. Record page/span, ordered prose units, equation numbers and source display groups, float IDs, citations, notes, and the final sentence before the next heading.

   **NeurIPS 论文检查清单。** 生成论文 Markdown 时，默认跳过整个 NeurIPS Paper Checklist。不要翻译或收录该节，不输出中英文标题、条目、问答、理由、指南、目录链接或省略提示。只在临时核对表中标记为“按要求跳过”，不计入漏译，补全译文时也不补回。从清单标题跳至下一同级或更高级章节，若无后续章节则到文末。保留其他附录及正文中对清单的正常提及。仅在用户明确要求收录时例外。

4. Translate contiguous sections in source order, not page fragments. Apply **Default Structured Abstracts** to the abstract; preserve every claim, condition, caveat, transition, and result elsewhere. Include all in-scope appendices unless explicitly omitted. Keep references as searchable original-language bibliographic text, never screenshots. After reviewing the methods, add or update the **Default Method Contribution Note** separately from the abstract.
5. For an existing draft, compare its ledger with the PDF and rebuild any condensed, reordered, or incomplete affected section; do not patch only the visible gap. Close each in-scope ledger row once its heading, ordered prose, closing sentence, equations, and floats match.
6. After text structure stabilizes, build one crop manifest; batch all new or affected figures, tables, algorithms, and prompt boxes; then inspect one labeled contact sheet plus risk-selected originals. Expand review only when evidence indicates a systematic error.
7. Apply **Translation quality and release criteria** before finalizing any translated text. Run all three checks and a Pandoc render on the final revision. Recheck any changed content.

**Release gate:** A rendered Markdown file is still a draft if its prose contains PDF/OCR token fragments or if an image has overlapping labels. Run `scripts/check_extraction_artifacts.py` before final delivery and inspect every reported line against the corresponding PDF passage. A nonzero result blocks delivery as a finished translation. Do not waive a systematic class of hits because the file renders or references resolve.

## Translation quality and release criteria

For translation, produce a target-language reading copy. In Chinese editions, use natural academic Chinese for all body paragraphs, captions, and appendices. Preserve names, defined English expansions, model identifiers, citations, equations, source crops and the original bibliography. Keep extraction notes, source paragraphs, alignment records and quality reports in the temporary work directory. Never append original-language paragraphs, even hidden in HTML, comments, escaped tags, code fences, or “英文原文 · PDF 第 n 页” blocks. Include bilingual prose only on explicit request.

- **Read across boundaries.** Map each source paragraph to its section before translating. Follow column order across pages. Temporarily detach intervening floats, join the text on both sides, repair discretionary hyphens without damaging model names, and read through the next full sentence. Translate the whole passage in context, including the clause introducing a formula and the definitions after it. Reinsert the floats at complete paragraph boundaries near their first references. Do not break a sentence with a figure, table, or page marker.
- **Translate from meaning.** Read complete source paragraphs and write the translation directly. If a passage contains invented content, missing conditions or repeated nonsense, return to the source and translate the whole affected section again.
- **保持论文口吻。** 中文译文直接陈述方法和结论，沿用原文视角。避免自行添加“作者指出”“文中提到”等转述语。涉及他人工作、假设或观点分歧时，保留归属、引文与限定。
- **按中文逻辑组织段落。** 同一结论对应多个条件时，合并重复判断，保留条件之间的逻辑关系。将过长的前置修饰语改成条件句，明确谁利用什么信息、采取什么行动。公式后的说明应讲清结果的含义和原文给出的用途，区分公式输入和相关现象，避免将相关性写成因果关系。
- **Verify terminology and values.** Maintain a short per-paper glossary of defined terms, case-sensitive identifiers, symbols and units. For each source–target pair compare entity names, citations, numerical values, comparators, ranges, exponents, signs, denominators, qualifiers and units. Inspect superscripts in the rendered PDF. For example, a processing length of $10^5$ is not 105. In a parameter-count column, “billions (B)” means 十亿（$10^9$）个参数; 5B parameters = 50 亿个参数. Preserve “5B” inside model names. B can also mean bytes or a variable; use its local definition.
- **Translate captions independently.** Read the entire caption and the visual. Separate the label and number from its text, translate the complete meaning including all definitions and conditions, and add the label exactly once. Verify each name against the original letter by letter (e.g. CogVideoX1.5-5B). Match the units to the column headings, preserve abbreviation mappings and reject phrases not supported by the source. For example, “Table 1. Frequently used notations.” becomes “**表 1。** 常用符号。”.
- **Review before packaging.** For each section, read the Chinese alone to catch shifts into third-party commentary, repeated conclusions, unclear referents and overloaded modifiers. Then compare with the full source span to check conditions, attribution and claim strength. Record the page range, cross-boundary joins, evidence for every caption and unit, and the remaining issues in the temporary ledger. If repairing an edition with source blocks, recover missing Chinese from the PDF before removing those blocks. Inspect all affected paragraphs, including those without warnings. Do not silence checks by hiding text or deleting a difficult passage.
- **Release only after both reviews.** Both Chinese prose review and source comparison are mandatory, independently of script results. A clean lint or Pandoc render proves neither accuracy nor completeness. If any section remains unverified, continue the work; if genuinely blocked, state the scope and keep it marked as a draft. Never report the batch as finished based on counts, sampled passages, translated abstracts or checked introductions and conclusions.

## Local-PDF-First Extraction

- For article extraction, use only the local PDF and local OCR/draft files unless the user explicitly requests web/arXiv/publisher sources. The PDF is authoritative for prose, order, equations, floats, captions, appendices, and references.
- Prefer direct extraction for searchable PDFs. Use OCR only when embedded text is unusable or requested; treat OCR and `pymupdf4llm` Markdown as drafts. Use an explicitly supplied local TeX/source file only to resolve ambiguity, and verify it against the PDF when versions differ.
- Create raw and layout baselines once:

```powershell
$pdf = "paper.pdf"
$stem = [System.IO.Path]::GetFileNameWithoutExtension($pdf)
pdftotext -enc UTF-8 $pdf "_raw_$stem.txt"
pdftotext -layout -enc UTF-8 $pdf "_layout_$stem.txt"
```

- Use PyMuPDF page sizes, words, blocks, and image rectangles with `pdftotext -layout` to resolve reading order, equation locations, and caption bounds. When baselines disagree, inspect the rendered PDF and PyMuPDF blocks.
- Clean converter artifacts such as `[@key]`, HTML anchors, `<figure>`, `<embed>`, `data-reference`, fenced raw equation environments, and unresolved `fig:...`/`eq:...` labels.
- Do not translate a whole `pymupdf4llm`/OCR draft directly and call it final. Segment by source paragraph, protect or reconstruct every inline mathematical expression before translation, and compare the resulting paragraph to the rendered PDF. Verify symbols, conditions and citations directly against the rendered PDF.
- Treat strings such as `_[N]`, `[and]`, `][`, mixed bracketed Chinese/English tokens, broken bold markers, and math operators stranded inside prose as extraction failures. Replace the affected paragraph from the source PDF; do not cosmetically strip brackets from a formula whose superscripts or subscripts are uncertain. If the formula cannot be reconstructed, mark that specific passage for review and do not report the paper as complete.
- Preserve title, authors, abstract, keywords, main text, in-scope appendices, and references. Remove biographies, headshots, and publisher/download/permission material unless requested.
- Force UTF-8 and repair mojibake, including broken punctuation, checkmarks, ligatures, accents, and names such as `Cramér-Rao`.

## Completeness And Translation Fidelity

- Translate as faithful section-level transcription, not summary, unless the user asks for compression. Preserve motivation, explanations, conditions, caveats, transitions, results, and closing conclusions.
- For a repair, rebuild the affected section from its heading to the next same-or-higher-level heading; never patch only the visible gap. Capture that full span from `pdftotext -layout` and PyMuPDF, including adjacent pages when a boundary touches a column/page break, display, or float.
- Use the ledger as the completion contract. Verify heading, ordered paragraphs/prose units, experimental conditions and qualifications, equations and source display groups, formal results, float mentions, citations, and the final sentence. Correct heading/equation counts alone do not prove completeness.
- Preserve prose immediately before and after formulas. If extraction sources disagree, trust rendered-PDF and PyMuPDF block inspection.
- Allow natural target-language restructuring, including faithful lists, but never replace several explanatory paragraphs with high-level bullets or lose a claim.
- Perform the expensive PDF comparison once per section, then use the ledger for coverage checks.

## Markdown Structure

- Use Markdown headings for paper hierarchy and keep article content, the **Publication Status Note**, the **Default Method Contribution Note** and any requested annotations. Remove wrappers, viewer/source notices, publisher status/download/permission material, and—unless requested—post-reference biographies and headshots.
- Translate only when requested and remain faithful unless rewriting or summarization is explicit.
- Treat the abstract and main text as separate abbreviation-definition scopes. At the first occurrence of an abbreviation in the main-text prose (normally the Introduction), give its full name and abbreviation even if it was already defined in the abstract, a heading, or an earlier figure/table caption. In Chinese, use `中文术语（English Full Name，ABBR）`; later occurrences within the same scope may use the abbreviation. Do not remove a source's first main-text expansion merely because the abstract already defines it. Preserve the English term in a named-term definition, for example `张量管秩（Tensor tubal-rank）`. Use the source-supported expansion; do not guess an unknown full name.
- Preserve English formal-result labels in localized bold leads, for example `**引理 II.1（Lemma II.1）：**` or `**命题 IV.1（Proposition IV.1）：**`.
- Preserve citations, equation and float references, and searchable original bibliography text; repair only line breaks.
- Put one space after a closing bold inline lead before same-line body text, for example `**命题 1：** 当 ...`. The Chinese **Default Method Contribution Note** uses its own punctuation and spacing.

### Publication Status Note

For each new paper or full-paper revision, place one unnumbered blockquote immediately after the title(s) and before the authors or abstract. Update an existing note in place. Keep it separate from numbered source footnotes. Use the following Chinese format, with equivalent labels in other languages.

```markdown
> 注：
>
> - **发表信息。** 本文是 2024 年的工作，发表于 CVPR 2024，并获选 Highlight。
> - **预印本。** arXiv 初稿于 2024 年 2 月 29 日提交，见 [论文页面](https://arxiv.org/abs/2402.19481)。
```

- Always include `**发表信息。**`. For a published paper, name the conference or journal and its publication year, e.g. `发表于 CVPR 2024` or `于 2025 年发表于期刊《…》`. If only acceptance is confirmed, write `已被…录用`. Include distinctions such as Highlight or Oral only when officially confirmed.
- If only an arXiv record is confirmed, write `目前仅查到 arXiv 预印本，尚未核实会议或期刊发表信息。` If neither record is verified, write `暂未核实会议、期刊或 arXiv 记录。` An arXiv PDF alone does not establish that a paper is unpublished.
- Include `**预印本。**` whenever an arXiv record is verified, even after formal publication. Link to `https://arxiv.org/abs/<id>` and use the v1 submission date from the submission history. Keep this date distinct from later revisions and the publication year. Omit unverified dates and omit this bullet if no arXiv record is confirmed.
- Match the title and authors against official proceedings, conference programs, journal or publisher pages, and arXiv. Limit online research to publication metadata and first-author homepages unless the user requests broader sourcing. If offline or instructed to use local files only, report only what the supplied evidence supports.

### First Author Homepage

- For every conversion, full-paper revision, or author metadata update, including each paper in a batch, try to find the first listed author’s homepage. Use the PDF byline and footnotes. If the PDF explicitly identifies co-first authors or equal contributors with the first author, check each separately. A correspondence marker alone does not imply first authorship.
- Search by name with the paper title or affiliation. Open the candidate page and confirm identity using the listed paper, matching email, or corroborating institutional and coauthor details. Prefer a personal academic homepage, then an individual university or lab profile. Avoid search results, publication indexes, and project pages as link targets.
- Link only the name in the Markdown byline, e.g. `[Author Name](https://example.org/)<sup>注 2</sup>`. Preserve spelling, order, affiliations, emails, and footnote markers. Update existing homepage links in place.
- When offline or restricted to local files, use only homepage URLs clearly attributed in the supplied materials. If identity or URL remains uncertain, leave the name unlinked and continue without a placeholder.

### Optional Outer Borders Around Text

Apply this technique **only when the user requests or selects an enclosing rectangular border around editable text**. Ordinary PDF-to-Markdown conversion does not enable it; keep normal paragraphs and sections in Markdown. This is distinct from preserving a source PDF's framed prompt as a cropped image.

- In VS Code Office Viewer (Vditor), an opening `<div>` followed by blank lines and Markdown paragraphs can render as an empty rectangle, with the paragraphs outside it. A successful Pandoc export does not verify this editor's preview.
- For a selected text box, use one self-contained HTML block: convert its internal Markdown to semantic HTML (`<p>`, `<strong>`, headings, and lists as appropriate), place all content inside the bordered `<div>`, and leave **no blank lines within that block**. Use blank lines before and after the whole block. Do not leave Markdown markers such as `**bold**` or `###` inside it expecting the previewer to parse them.
- Preserve all text, order, emphasis, and any existing square markers. Do not add square markers by default. Keep unrelated content and chapter boundaries outside the box, and escape literal HTML-sensitive text when constructing HTML.

```html
<div class="phrase-box" style="border: 1px solid #666; padding: 14px 18px; margin: 18px 0;">
<p><strong>Related expressions</strong></p>
<p><strong>■ ratings</strong></p>
<p>The number of people who watch a particular TV programme.</p>
</div>
```

Validate a short box and a long or multi-entry box in the user's actual previewer or its bundled rendering engine: the border must enclose all content, emphasis must render, and long lines must wrap without overflow. Do not claim to have checked the live editor when using a separate reproduction. Avoid substituting a single-column table without checking its width; Vditor may squeeze long examples into a narrow column. HTML boxes may be read-only in visual editing mode; their text remains editable in Markdown source. If the target viewer disables HTML, choose a supported alternative with the user rather than silently dropping the requested border.

### Default Structured Abstracts

For every paper translation, automatically rewrite the translated abstract into a clearer rhetorical structure. Reorganize rather than expand: treat the source abstract as a closed information set, preserve approximately the same information density, and consult the paper body only to clarify ambiguous wording, verify terminology, or resolve an inconsistency.

- First map the source-supported background, problem, proposed method, distinct mechanisms, implementation or evaluation, quantitative results, and implication.
- For Chinese output, use short bold inline lead-ins in this order when the corresponding content exists: `**背景。**`, `**问题。**`, `**方法。**`, and a source-appropriate result label such as `**实现与结果。**`, `**评估与结果。**`, `**仿真与结果。**`, or `**实验结果。**`. For another target language, use natural equivalents in that language.
- Omit any category that the source abstract does not contain. Never fill a missing category with mechanisms, datasets, hardware, metrics, limitations, or conclusions found only in the paper body.
- Keep background, problem, and results as connected prose. Under `**方法。**`, use one shallow unordered list only when the abstract contains multiple genuinely distinct, parallel mechanisms; otherwise keep the method in connected prose. Derive the mechanism count and order from the source instead of imposing a fixed taxonomy.
- Write each method item as `- **机制名称或直接作用。**` followed by its operation, input or adaptation signal, and intended effect, but include only details stated in the source abstract. When the source highlights selected designs without claiming completeness, introduce them as `摘要重点介绍以下设计：` rather than `其核心设计包括：`.
- Preserve every citation, qualifier, value, unit, baseline, condition, metric, and causal relationship. Do not strengthen the conclusion or replace the abstract with a summary.
- If the user explicitly requires an unstructured abstract, preserve the same rhetorical order in connected prose without inline labels or bullets.

### Default Method Contribution Note

**适用范围。** 新建论文 Markdown、修订全文时，默认逐篇总结方法贡献。用户要求“补充 abs 注释”“总结摘要创新点”或更新已有贡献总结时，也按以下规则撰写。仅补注时只更新总括句和分类列表，保留摘要正文、其他阅读注释、图表和原文脚注。用户要求仅保留原文或不加注释时省略。其他局部修复不触发此项。

**先用一句话概括，再按贡献分类。** 两部分都要写。用输出语言写在完整摘要之后、关键词或下一节之前，无摘要时放在引言之前。使用一个不编号的 `> 注：` 引用块。已有摘要阅读注释时，把总括句和分类列表放在该块最前面，用一行 `>` 与后面的原有解释隔开。更新时移除旧版贡献列表，避免重复。

- **总括句。** 开头用一句准确直白的话说明论文重点解决的具体问题和核心思路。让读者单看这一句就能理解这项工作要解决什么困难。避免泛泛地说“提升效率”，也不要用“本文的贡献如下”代替总结。
- **分类必需，类别名称灵活。** 对照引言中的贡献陈述和正文，按实际贡献性质归类。“算法创新”“训练策略创新”“工程实现贡献”只是推荐用语，也可用“问题建模”“理论分析”“推理策略设计”“数据构建”等。只写有依据的类别，不凑数。不要把方法小节标题、技术名或操作步骤直接当作贡献类别。
- **两级列表。** 默认用一级条目 `> - **贡献类别**` 归类，在其下用二级条目 `>   - **具体工作（原文节号）**：说明。` 展开。每个子项用一至两句说明本文新增或改变了什么，保留关键依据、操作和直接作用。同一类下可以有一个或多个子项，不为凑数拆分同一贡献。跨节时合并列出相关节号，未编号时用原文小节名。
- **核实创新归属。** 同一机制在不同环节的应用归入对应贡献。不把常规配置、沿用的技术或消融收益单列为新算法。独立的工程实现应写清所基于的技术和实际改动。新颖性依据不足时使用中性类别。

以下 PAROAttention 示例展示总括句、分类和内容详略。按论文实际贡献调整类别、条数和节号。

```markdown
> 注：
>
> PAROAttention 通过重排视觉 token，把分散的重要注意力权重集中到少数块中，让图像和视频生成模型能跳过更多计算块，同时减小低比特量化误差。
>
> - **算法创新**
>   - **按注意力头重排 token（4.1）**：在视频生成中，PARO 离线比较帧、高、宽三个维度的六种排列，综合稀疏块占比和块内权重差异，为每个注意力头选择展开顺序。
> - **推理策略设计**
>   - **离线生成稀疏掩码（4.2）**：对重排后的注意力图分块求和，保留权重总和达到阈值的块，推理时无需在线预测掩码。
>   - **跨时间步共享掩码（4.2）**：去噪前半程的注意力模式变化较大，每步使用独立掩码。后半程的模式趋于稳定，各步共用一张掩码以减少存储开销。
>   - **分块量化（4.3）**：按 FlashAttention 的计算块对权重分组。第 4.1 节的重排让大小相近的权重集中在同一组，减少因少数大值拉大量化步长而产生的舍入误差。
> - **工程实现贡献**
>   - **重排与写回融合（4.1）**：前一个算子写回输出时直接按新顺序存放 token，省去一次额外的数据搬移。
>   - **块稀疏注意力内核（4.2、5.1）**：基于 SageAttnV2 改造 CUDA 内核，使其能按掩码跳过整块计算，并支持低比特矩阵乘法。
```

### Footnotes And Margin Notes

- Convert every source footnote, page-bottom note, sidenote, margin note, or numbered corner-note callout into an ordinary Markdown annotation block. Do not use Markdown footnote definitions such as `[^1]:`, HTML tooltips, or leave note text detached at the original PDF page boundary.
- In Chinese Markdown, replace the source callout at the relevant sentence with `<sup>注 n</sup>`, assigning `n` in source occurrence order unless the source already provides stable numeric note labels.
- Place each annotation block at the end of the smallest section or subsection containing its callout, after that subsection's normal prose and before the next same-or-higher-level heading. Keep multiple notes in source order, and define a multiply referenced note only once.
- Format each Chinese annotation as a standalone blockquote, with a blank line before it:

```markdown
正文中的相关陈述。<sup>注 1</sup>

> **注 1：** 这里是忠实转换后的注释内容。
```

- Preserve the full note content, citations, formulas, qualifications, and cross-references. Keep editorial notes separate from source footnotes. Never invent or renumber a source footnote to accommodate an editorial note.

## Non-Article Boilerplate To Remove

Preserve the **Publication Status Note** and **Default Method Contribution Note** when removing boilerplate. Remove other text outside the paper's title, authors, abstract, sections, appendices, references, figures, or tables. This is especially important for IEEE early-access or accepted-version PDFs whose page headers/footers repeat publication-status notices.

Always remove boilerplate patterns such as:

- `This article has been accepted for publication in ...`
- `This is the author's version which has not been fully edited and content may change prior to final publication.`
- `Citation information: DOI ...` when it belongs to an accepted-version/status notice rather than the paper's own title-page metadata.
- `Current version has not been fully edited`, `content may change prior to final publication`, `early access`, `accepted manuscript`, `author's accepted manuscript`, and similar publication-status banners.
- `Authorized licensed use limited to ...`, `Downloaded on ... from IEEE Xplore`, `Restrictions apply`, `Personal use is permitted`, `republication/redistribution requires IEEE permission`, publisher copyright notices, and page-level permission footers.
- Pasted-document/source markers such as `pasted document`, `copied from`, `clipboard`, `source document`, `PDF extracted text`, `generated from`, or any user/tool wrapper text that is not in the paper itself.

Do not move these boilerplate lines to the beginning or end of the Markdown; omit them entirely. If a DOI appears as ordinary article metadata in the paper's title block, it may be kept. If it appears only as part of an accepted-version citation notice, remove it with that notice.

## Math Rules

- Use `$...$` for inline formulas.
- Use `$$ ... $$` for display formulas.
- Do not use `\(...\)` or `\[...\]` in Markdown output.
- Preserve equation numbers. Use `\tag{n}` for an isolated display; for a source display group with separately numbered rows, keep one display and put each number in a rightmost `aligned` column such as `&& \text{(21)}`.
- Preserve the PDF's equation grouping as part of source fidelity. Keep a property, definition, cases list, brace system, or uninterrupted aligned block in one `$$...$$` block using `aligned`, `alignedat`, `array`, or `cases`; never split it merely to attach separate tags. Because multiple `\tag` commands inside `aligned` are renderer-fragile, use manual right-column labels for grouped rows.
- Use `aligned`, `array`, `cases`, or `split` environments when needed for multi-line equations, constraints, and piecewise definitions.
- Do not leave display-equation operator lines where `=`, `+`, or `-` appears alone or begins a row before the math term. When breaking long equations, keep the operator with the expression on the same row. Prefer aligned rows such as `&= \mathbf{A}\mathbf{x}\\` and `&\quad+ \mathbf{B}\mathbf{x},` instead of raw rows like `=`, `+\mathbf{B}\mathbf{x}`, or `-\mathbf{C}\mathbf{x}`. This rule applies inside blockquotes too.
- Recover display equations from the local PDF and preserve the paper's numbering, including subequations like `\tag{12a}` and `\tag{12b}`. If the user explicitly provides a local TeX/source file, use it only as a secondary aid and verify the result against the PDF.
- Remove display wrappers such as `\begin{equation}`, `\end{equation}`, `\begin{subequations}`, and `\label{...}` from final Markdown unless they are needed inside a renderer-compatible `aligned`, `array`, `cases`, `split`, or `align` body. The final display should be wrapped by `$$ ... $$` and numbered with `\tag{...}`.
- Do not leave math/OCR placeholders such as `picture intentionally omitted`, `Start of picture text`, `formula-not-decoded`, `<!-- formula-not-decoded -->`, or equation screenshots in place of recoverable formulas. Replace them with LaTeX or, if unrecoverable, state a short note rather than silently omitting the equation.
- Treat dimension/domain enrichment as an optional notation pass. Enable it only when the user requests explicit dimensions/domains or when repairing an existing Markdown draft that already follows this convention; otherwise preserve the source equation without adding notation absent from the PDF.
- When this pass is enabled, annotate each variable at its first actual defining equation throughout the paper, not only in the optimization-problem section. Append the membership directly to the end of the original defining right-hand side, before punctuation and `\tag{n}` or the row's manual equation label, for example `\mathbf{y}(t)=\cdots\in\mathbb{C}^{M\times1},\tag{3}`.
- Do not create a separate membership-only formula or repeat the variable before its defining equality. In a grouped `aligned` display, write each row as `\mathbf{h}_{ri}=\cdots\in\mathbb{C}^{L\times1}, && \text{(8a)}` rather than `\mathbf{h}_{ri}\in\mathbb{C}^{L\times1},\qquad \mathbf{h}_{ri}=\cdots`.
- Use `\mathbb{C}^{...}` for complex vectors, matrices, and tensors; use `\mathbb{R}^{...}` for explicitly real-valued arrays. For scalar outputs, use `\in\mathbb{C}`, `\in\mathbb{R}`, or a justified subset such as `\in\mathbb{R}_{+}`. Do not invent dimensions: if the paper context does not determine one confidently, leave that definition unchanged or add a short translator note rather than guessing.
- Prefer renderer-compatible piecewise formulas, for example:

```latex
$$
\bigl[\mathcal{P}_{\Omega}(\boldsymbol{\mathcal{A}})\bigr](i_1,i_2,i_3) = \left\{
\begin{array}{ll}
\boldsymbol{\mathcal{A}}(i_1,i_2,i_3), & \mathrm{if}\ (i_1,i_2,i_3)\in\Omega,\\
0, & \mathrm{otherwise.}
\end{array}
\right.
\tag{7}
$$
```

## Formal Results

- Translate every formal-result label and statement as ordinary Markdown, including theorems, propositions, lemmas, corollaries, facts, remarks, definitions, and similar results. Do not place a formal result in `\boxed`, a Markdown blockquote, an HTML container, or a Markdown table merely for emphasis.
- Use a localized bold inline lead that preserves the English result type and source numbering, for example `**定理 1（Theorem 1）：**`, `**命题 IV.1（Proposition IV.1）：**`, or `**引理 II.1（Lemma II.1）：**`, followed by the translated statement as ordinary prose.
- Keep a short statement on the same line as its bold lead. If a statement contains a long, multi-line, or numbered formula, put the prose statement first and place the formula in a separate ordinary `$$...$$` display. Preserve the source's equation grouping and numbering.
- Preserve lists of conditions or properties as ordinary prose or a shallow Markdown list when that improves readability. Do not convert explanatory prose into math-only text.
- After any formal-result statement and its formulas, insert one blank line and put the proof in a separate Markdown paragraph localized to the target language. Its bold label must begin at column 1, for example `**Proof:**` or `**证明：**`; do not indent it or append it to preceding text on the same line.
- End an actual proof with inline math `$\blacksquare$`. A location note such as `**Proof:** See Appendix A.` is not an actual proof and gets no QED. Preserve whether the source supplies a proof or only a location note; do not invent either.
- Keep proof text outside display math, blockquotes, lists, tables, and HTML containers. Put associated numbered equations in ordinary displays before or within the proof as their source order requires.

## Tensor And Symbol Conventions

- Tensors must be bold and calligraphic for Latin tensor variables:

```latex
$\boldsymbol{\mathcal{X}}$
$\boldsymbol{\mathcal{D}}$
$\boldsymbol{\mathcal{E}}$
$\boldsymbol{\mathcal{L}}$
$\boldsymbol{\mathcal{R}}$
```

- Uppercase Greek tensor variables must be bold:

```latex
$\boldsymbol{\Lambda}$
$\boldsymbol{\Gamma}$
$\boldsymbol{\Phi}$
$\boldsymbol{\Theta}$
```

- Preserve tensor styling under hats, stars, subscripts, and superscripts:

```latex
$\widehat{\boldsymbol{\mathcal{X}}}_{k+1}$
$\boldsymbol{\mathcal{X}}^*$
$\boldsymbol{\Theta}_{\boldsymbol{\mathcal{G}},k}$
```

- User notation preference: write vectors with lowercase bold italic symbols using `\boldsymbol{...}`, for example `$\boldsymbol{s}$` and `$\boldsymbol{x}$`. For Latin vector names, normalize uppercase forms such as `\mathbf{S}` or `\boldsymbol{S}` to `\boldsymbol{s}`; this requested notation convention takes precedence over preserving the PDF's vector typography and letter case. Apply each vector mapping consistently throughout prose, definitions, equations, and appendices, including hats, subscripts, superscripts, transposes, and conjugates. Identify vectors and their components from definitions and dimensions before renaming; do not blindly lowercase matching letters in matrices, tensors, sets, operators, or unrelated scalars. Scalar components of a renamed vector must use the same lowercase base letter in ordinary math italics, without bold formatting: `$\boldsymbol{s}=[s[0],s[1],\ldots,s[N-1]]^{\mathrm T}$`. Apply the component mapping throughout prose, equations, and appendices, including indexed, superscripted, and conjugated forms such as `S[n]` -> `s[n]`, `S^{(m)}[n]` -> `s^{(m)}[n]`, and `S[n]^*` -> `s[n]^*`. Check that no old uppercase component notation for that vector remains. If lowercasing would collide with a different existing vector, resolve the naming ambiguity before applying the mapping.
- User notation preference: Latin matrix names use uppercase bold upright letters, for example `$\mathbf{A}$`, `$\mathbf{A}^H$`, and `$\mathbf{A}^{\dagger}$`. Normalize lowercase matrix names only after confirming their matrix role from definitions and dimensions; this preference takes precedence over the PDF's matrix typography and letter case. If uppercasing collides with another quantity, use a meaningful distinguishing subscript, for example `$\mathbf{y}$` -> `$\mathbf{Y}_{\mathrm{TD}}$` for a time-domain frame when `$\mathbf{Y}$` already denotes its frequency-domain counterpart. Apply the mapping consistently throughout editable prose, definitions, equations, and appendices, preserving accents and operations; keep original PDF crops unchanged.
- Write a matrix's scalar entries using the full matrix symbol in square brackets with row and column subscripts: `$[\mathbf{A}]_{n,m}$`, for example `$[\mathbf{Y}_{\mathrm{TD}}]_{n,m}$` instead of `$y_{n,m}$`. Preserve index order and any matrix qualifiers. Apply this convention consistently wherever the expression denotes that matrix entry, including elementwise defining equations; do not rename unrelated scalar samples or vector components.
- Scalars remain ordinary math italics, for example `$k$`, `$N$`, `$r$`, `$\lambda$`, `$\mu$`, `$\alpha$`, `$\beta$`, and `$\delta$`.
- Sets and domains are not tensor variables, for example `$\Omega$`, `$[n_1]$`, and `$\mathbb{R}^{n_1\times n_2\times n_3}$`.

## Functions And Operators

- User notation preference: use `\odot` for the Hadamard (element-wise) product throughout editable Markdown, including notation definitions, prose, equations, examples, and appendices. Normalize source symbols such as `\ast`, `*`, or `\circ` only when their meaning is confirmed to be the Hadamard product; this preference takes precedence over preserving the source glyph. For example, write `$\mathbf{V}\odot\mathbf{M}=\mathbf{V}\odot(\mathbf{B}\mathbf{F}^{T})$`. Preserve stars used for nuclear norms (`\|\mathbf{M}\|_\ast`), conjugation, adjoints, convolution, or other meanings. If the source uses `\odot` for a different operation, disambiguate the notation consistently rather than merging the operations. Keep original PDF crops unchanged.
- Do not bold function or operator names:

```latex
$\mathcal{F}_{\mathrm{att}}$
$\mathcal{P}_{\Omega}$
$\mathcal{T}_{\tau}$
$\mathcal{L}$
```

- If a function subscript names a tensor variable, keep that tensor variable bold:

```latex
$g_{\boldsymbol{\mathcal{X}}}$
$h_{\boldsymbol{\mathcal{E}}}$
$\mathcal{F}_{\boldsymbol{\mathcal{G}}}$
$\mathcal{F}_{\boldsymbol{\mathcal{H}}}$
```

- Use standard operators where appropriate: `\operatorname{prox}`, `\operatorname{rank}`, `\arg\min`, `\min`, `\max`, `\mathrm{FFT}`, and `\mathrm{att}`.

## PDF-Cropped Visual Assets

- By default, capture every figure, table, algorithm/procedure/scheme/pseudocode float, and complete framed prompt as a direct crop from the rendered source PDF. Skip screenshots only when the user requests text-only/no images. Never synthesize or redraw a final asset from OCR, Markdown, CSV, HTML, TeX, or hand-entered values.
- Include the complete original visual and caption/title. For algorithms include borders/rules, line numbers, indentation, inputs/outputs, and all rows; for prompts include frame, title, role labels, placeholders, punctuation, and full body.
- Keep searchable Markdown captions for figures and tables. For translations, provide the complete translated caption below the original-caption crop. Add editable tables, algorithms, or prompts only when explicitly requested; keep the crop primary unless text-only output is requested. Never invent damaged table values or replace an algorithm with only a list.

### Side-by-Side Figures

- **Default to one crop per aligned row of figures.** When figures sit side by side as one visual block on the same page, capture the whole row directly from the PDF, even across columns and even when each figure has its own number and caption. For example, keep Fig. 2(a–b) and Fig. 3(a–b) together in `fig02-03.png`. Preserve the original spacing, every panel label and subcaption, and both full captions. Use the lowest caption edge across the row for the bottom boundary.
- Embed the shared image once, name all figure numbers in the alt text, and place each complete searchable caption in its own paragraph below the image, in source order. Keep each figure's number and cross-references distinct. Translate each caption separately in translated editions.
- Split the row if the user asks, or if a single rectangle would capture unrelated material such as body text under the shorter caption. Figures merely near one another in independent column flows remain separate.

### Asset Layout

- Keep the PDF and Markdown as package siblings and assets under `<paper-folder>/assets/<paper-title>/`. Use stable names such as `fig01.png`, `fig09a.png`, `table01.png`, `alg01.png`, `procedure01.png`, and `prompt01.png`, never raw extractor names. Reference them relatively:

```markdown
![Fig. 1. Architecture of the proposed model](assets/paper-stem/fig01.png)

Fig. 1. Architecture of the proposed model.
```

### Image Alt Text And Mathematical Captions

- Keep image alt text (the text inside `![...]`) short and plain: use the figure/table number and a concise descriptive title. Do not put LaTeX formulas, math delimiters, or a full symbol glossary inside it. VS Code Office Viewer (Vditor) can extract formulas from alt text and display them as a stray cluster above the image even when the image link is syntactically complete.
- Preserve the complete searchable caption, symbol definitions, and formulas in a separate ordinary Markdown paragraph below the image, separated by a blank line. Use the normal Markdown math delimiters there. When repairing this issue, simplify only the alt text and retain the image path and full caption.

```markdown
![表 I：主要符号](assets/paper-stem/table01.png)

表 I：符号。$N$ 为 token 序列长度，$d$ 为单头维度；$Q,K,V$ 分别为查询、键和值矩阵。
```

### Crop Manifest And Boundary Rules

Before creating or repairing final image assets, build a crop manifest for every figure, table, algorithm, and procedure. The manifest can be a short temporary text table, JSON, CSV, or comments in the working notes, but it must record:

- Float ID(s) and filename. For a grouped row, record all figure IDs and their individual caption bounds in one entry with one shared crop rectangle and filename.
- Source PDF page number and whether the float is one-column, two-column, full-width, multi-panel, split across columns, or continued across pages.
- Caption/title text block coordinates from PyMuPDF or `pdftotext -bbox-layout`.
- Visual-body bounding box estimate and final PDF-point crop rectangle.
- QA status: candidate inspected, final asset inspected, and image reference verified.

Use the manifest to catch page-number mistakes, off-by-one page indexing, reused crop rectangles, and assets whose aspect ratio is implausible for the source float. If a crop is generated without a manifest entry, treat it as incomplete.

When determining boundaries, prefer rendered page inspection plus text-block coordinates over image extraction order. The crop must:

- Exclude page headers, footers, page numbers, copyright/download boilerplate, and neighboring body text.
- Include the complete visual body, all panel labels, axes, legends, callouts, table rules, algorithm line numbers, and the original PDF caption/title.
- Include both the label and caption text when the PDF separates them into different text blocks, such as `Fig. 2.` in one block and the caption sentence in another.
- Stop before the next unrelated body-text block. If the caption is below the visual, set the bottom crop boundary just after the caption block, normally `caption_y1 + 2..4` PDF points, and verify that this does not intersect the following paragraph.
- Start after the previous unrelated paragraph or header. If the caption/title is above the visual, start at the title/caption block and not at the paragraph above it.
- For two-column pages, keep the crop within the intended column unless the source float or grouped figure row spans both columns. For full-width floats, verify that the left and right edges cover the entire visual and all wrapped caption lines.

Normalize ligatures and whitespace when searching for captions in extracted text. For example, match both `Unified` and `Uniﬁed`, and collapse line breaks before comparing caption strings.

### Repair Existing Crops

When the Markdown already exists and the user reports bad figure/table crops:

1. List Markdown image references and final asset dimensions before editing.
2. Build one labeled final-asset contact sheet first. Use it to classify assets as clean, suspicious, or failed.
3. Open every reported, failed, and suspicious asset at original detail. For a shared automated batch, inspect at least one clean representative for each distinct page layout or crop rule.
4. Render page contact sheets or coordinate-grid pages for the source PDF pages that contain suspicious assets.
5. Rebuild or update the crop manifest for the affected assets, including source page, caption block, visual body, and final crop rectangle.
6. Re-crop only affected assets unless the contact sheet or manifest suggests a systematic error. Systematic errors include wrong page numbering, column offsets, reused rectangles, DPI/point scale mistakes, cropped captions, neighboring paragraph text, and aspect ratios that do not match the source float.
7. Rebuild the contact sheet once after the write batch. Re-open failed/suspicious assets and layout representatives; expand to all changed assets only if the representative fails or the error is systematic.
8. Do not generate a contact sheet or inspect an asset in parallel with overwriting the same asset file. Finish all image writes first, then read assets for QA.

### Choose One Asset Extraction Path

- Prefer PDF-point page crops for ordinary translation because they preserve vector content, panel labels, and the original caption in one operation.
- Do not run `pdfimages` automatically before cropping. Use it only when a raster-heavy figure benefits from lossless extraction and its complete caption can still be preserved in the final source-PDF crop.
- Choose the extraction path once per float type or layout group, record it in the manifest, and batch assets sharing the same rule.

### Render And Crop When Needed

Use page rendering and cropping when:

- Figures are vector drawings or tables that `pdfimages` cannot extract as complete images.
- The user wants original table appearance rather than Markdown-reconstructed tables.
- Extracted images are incomplete, split across objects, or missing labels/captions.

Render pages at high resolution, usually 300 DPI for tables and 300-600 DPI for dense plots:

```powershell
pdftoppm -f 3 -l 3 -png -r 300 paper.pdf assets/paper-stem-tmp/page
```

Crop the target region from the rendered page. Determine crop coordinates from PDF text/word bounding boxes, visual inspection, or stable page geometry:

```powershell
pdftotext -bbox-layout -f 3 -l 3 -enc UTF-8 paper.pdf assets/paper-stem-tmp/page3_bbox.html
```

Prefer PDF-point coordinate crops for repairs and tight figure/table crops. This avoids pixel/DPI scale mistakes and makes small corrections repeatable. Use text blocks to verify caption bounds, then render the same PDF rectangle:

```powershell
@'
from pathlib import Path
import fitz

pdf = Path("paper.pdf")
doc = fitz.open(pdf)
page = doc[3]  # zero-based page index
for x0, y0, x1, y1, text, *_ in page.get_text("blocks"):
    if "Figure 2:" in " ".join(text.split()):
        print((x0, y0, x1, y1), text.strip())

rect = fitz.Rect(318, 74, 560, 216)  # PDF points
pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72), clip=rect, alpha=False)
pix.save("assets/paper-stem/fig02.png")
'@ | python -
```

When printing PyMuPDF text blocks on Windows, force UTF-8 output so ligatures and accented characters do not crash the coordinate-inspection script:

```powershell
@'
import sys
from pathlib import Path
import fitz

sys.stdout.reconfigure(encoding="utf-8")
pdf = Path("paper.pdf")
doc = fitz.open(pdf)
page = doc[3]
for x0, y0, x1, y1, text, *_ in page.get_text("blocks"):
    s = " ".join(text.split())
    if s:
        print(f"{x0:.1f},{y0:.1f},{x1:.1f},{y1:.1f}\t{s}")
'@ | python -
```

When cropping screenshots from rendered PDF pages, include the original PDF figure/table/algorithm title or caption together with the visual by default. Only crop the visual body alone if the user explicitly asks for image-only assets. Use a tight crop: include the complete visual and complete caption, but exclude adjacent body text above or below, page headers, footers, and figures outside the intended group. If the caption is below the visual, end the crop just after the caption baseline; if the title/caption is above the visual, start the crop at the title/caption and not at the preceding paragraph. Save crops as final named assets such as `fig01.png`, `table01.png`, or `alg01.png`.

When a caption is available as a text block, set the bottom crop boundary to at least the caption block's `y1` plus a small margin, usually 2-4 PDF points, unless that would include the next paragraph. For side-by-side figures, apply the margin to the lowest caption in the group and check for body text in every column.

If a caption is immediately followed by body text, inspect the PDF blocks before accepting the crop. The final crop rectangle must include the caption block and must not overlap the next body-text block. A crop that contains even one visible line from the following paragraph is failed and must be tightened.

Never create final figure/table screenshots by drawing a new image from Markdown, CSV, OCR output, HTML, or hand-entered values. Text extraction can guide crop coordinates and Markdown captions, but the final screenshot asset must be cut from the original PDF rendering.

Before accepting a crop, inspect it visually. Reject and re-crop if:

- Any neighboring paragraph text is visible above or below the figure/table/algorithm.
- The visual body is clipped at any edge.
- The caption/title is clipped, truncated, or missing.
- The crop has excessive whitespace that makes the figure hard to read in Markdown.
- Labels or glyphs show doubled strokes, overprinting, unreadable downsampling, or unexpected Chinese/English text absent from the same region of the source PDF. Inspect the source page at high zoom to distinguish a damaged source figure from a damaged extraction. For a low-resolution extraction, re-render the **PDF rectangle** at at least 3x; never enlarge the old PNG and call it repaired. If the source itself is damaged, seek a clean embedded raster/vector component or explicitly label a faithful reconstruction; do not silently pass through the defective figure.

For figures, tables, or algorithms placed close to surrounding paragraphs, use a second pass with tighter coordinates after visual inspection. Do not accept a crop only because it contains the full caption/title; it must also exclude unrelated body text.

### Full-Set Crop QA Pass

When any crop is reported as wrong, or a paper has dense float layouts, use a layered crop QA pass. Always review the full final asset set through a readable contact sheet; reserve original-detail inspection for risk evidence and representative sampling.

1. Render the relevant PDF pages and make a page contact sheet so source placement is visible.
2. Create or update the crop manifest before recropping. Mark every asset as pending until it has both a source-page/caption coordinate and an inspected final image.
3. Make a contact sheet of **every image referenced by the Markdown**, including converter-named `img*.png` as well as `fig*.png`, `table*.png`, `alg*.png`, and `procedure*.png`, labeled with filename and pixel size. Review at readable size; a sheet that shrinks labels below legibility is insufficient. This full-set review is mandatory after any crop or re-crop batch.
4. Inspect every thumbnail for clipped visual content or captions, neighboring body text, excessive whitespace, odd dimensions/aspect ratios, table/algorithm borders tight to the edge, wrapped captions or legends extending beyond the crop, and crops that accidentally include a neighboring column figure.
5. Open reported, failed, and suspicious assets at original detail. Also open one clean representative for each distinct page layout, crop rule, or automated batch. A representative failure makes the whole associated group suspect.
6. If the error indicates wrong page numbering, coordinate scale/DPI mismatch, column offset, reused crop boxes, page-margin shifts, or missing captions, inspect and re-crop the affected group. Escalate to the entire set only when the affected group cannot be bounded reliably.
7. Re-crop affected assets until each:
   - contains the complete visual body and the original PDF caption/title;
   - includes table labels and titles such as `TABLE I`, `TABLE II`, and all table rows/footnotes;
   - includes algorithm labels and titles such as `Algorithm 1`, all line numbers, inputs/outputs, and all pseudocode rows;
   - excludes adjacent body text, unrelated formulas, floats outside the intended group, page headers, and footers;
   - has no clipped axes, legends, labels, table/algorithm borders, line numbers, or wrapped caption text.
8. Treat a grouped figure row as one crop. Verify every figure number and caption against the manifest and check that the shared image appears only once. Crop other floats individually. Extend the right edge far enough for wrapped captions and legends, and end the bottom edge just after the caption, table border, or algorithm rule.
9. Rebuild the asset contact sheet after each actual write batch, not after coordinate-only analysis. Repeat until all thumbnails are clean and risk samples pass; then run image-reference QA and remove temporary files.

### Per-Asset Rules

- **Tables:** Preserve the title, layout, formulas, rows, alignment, and footnotes in the crop. An editable Markdown table is an explicit-request supplement; do not duplicate both forms unless requested.
- **Algorithms/procedures:** Crop the complete float. A supplied TeX algorithm source may clarify content but does not replace the PDF crop. If editable output is requested, place the transcription after the screenshot.
- **Prompt boxes:** Insert the complete crop at its source reading position. Do not transcribe or translate the full prompt unless editable text is requested; otherwise add at most a concise translated description.
- **Figures:** Crop the visual with its original caption. Keep panels and their subcaptions together by default. Apply **Side-by-Side Figures** to aligned rows with separate figure numbers. Inspect every figure on the contact sheet and open page-edge, failed, or unusual-aspect-ratio cases at full detail.

### Deterministic Markdown QA

Before every final delivery, run the bundled audit whether or not the paper contains images. It checks image references, missing and unreferenced assets, bibliography numbering, unsupported math delimiters, common placeholders, formal-result proof layout, and adjacent individually tagged displays that may have split a source equation group:

```powershell
python path/to/pdf-paper-to-markdown/scripts/audit_markdown.py paper.md
python path/to/pdf-paper-to-markdown/scripts/check_math_operator_lines.py paper.md
python path/to/pdf-paper-to-markdown/scripts/check_extraction_artifacts.py paper.md
```

Check that the NeurIPS Paper Checklist is absent and any following appendices remain intact. Pass `--include-neurips-checklist` to `audit_markdown.py` only when the user explicitly requests the checklist.

For Chinese translations with custom filenames, append `--chinese` to both audit_markdown.py and check_extraction_artifacts.py. Both invoke translation_quality.py automatically. Use `--bilingual` only when explicitly requested; it permits parallel prose but leaves repetition, terminology and scale checks active. Investigate warnings against the PDF. If a genuine false positive occurs, refine the rule and regression-test the example. Do not override a warning to make a monolingual translation pass.

Remove temporary raw extraction folders, rendered-page folders, bbox files, and contact sheets after final assets are verified.

## QA Checklist

Before finalizing, check:

- Check that the **Publication Status Note** appears once below the title(s), distinguishes publication, acceptance and preprint status, and gives the verified venue and year where available. For arXiv papers, check the paper link and any initial submission date against v1.
- Check that each first-author lookup was attempted when possible and that each verified homepage appears once on the correct name in the byline.
- For every translated paper, the abstract has been reorganized using **Default Structured Abstracts** unless the user explicitly requested an unstructured abstract. Every structural category is supported by the source abstract; parallel method bullets match the source-supported mechanism count and order; and no paper-body-only detail was added to the abstract itself.
- Every abstract citation, qualifier, value, unit, baseline, condition, metric, and conclusion strength matches the source abstract after restructuring.
- Verify that the **Default Method Contribution Note** appears once when applicable. Check that one plain sentence identifies the main problem and approach before the list. Verify that the top-level items name contribution categories and their nested items identify the specific work, cite the correct sections and explain the change. Distinguish adaptations from independent innovations and merge duplicate claims. Preserve other reader notes.
- Check abbreviation introductions separately in the abstract and main text: each known abbreviation has its full name at its first main-text prose occurrence, even when the abstract or an earlier caption already uses or defines it. Later uses should not repeatedly expand it without a reader-facing reason.

- No inline math delimiters remain as `\(` or `\)`.
- No display math delimiters remain as `\[` or `\]`.
- No raw equation wrappers or LaTeX labels remain in final Markdown unless deliberately used inside a display body: `\begin{equation}`, `\end{equation}`, `\begin{subequations}`, `\label{...}`.
- `$` delimiters are balanced on each Markdown line unless a deliberate multi-line inline formula is present.
- Display equations have the expected numbering, either as `\tag{...}` for isolated displays or right-column labels for grouped rows. Compare display boundaries with the rendered PDF: a source property, definition, case list, or brace system shown as one visual group remains one Markdown display. Treat adjacent individually tagged displays with no prose between them as suspicious; verify that no main number or subequation letter is missing.
- No display-equation row has a bare operator at the start or by itself, especially `=`, `+`, or `-`. Run `python path/to/pdf-paper-to-markdown/scripts/check_math_operator_lines.py paper.md` and fix every reported line before delivering.
- No formula/image extraction placeholders remain, including `picture intentionally omitted`, `Start of picture text`, `formula-not-decoded`, `<!-- formula-not-decoded -->`, `<!-- image -->`, and OCR-only equation image text.
- Tensor variables are not left as plain `\mathcal{X}`, `\mathcal{D}`, `\mathcal{E}`, `\mathcal{L}`, `\mathcal{R}`, `\mathcal{S}`, `\mathcal{G}`, or `\mathcal{H}`.
- Greek tensor variables are not left as plain `\Lambda`, `\Gamma`, `\Phi`, or `\Theta`.
- Function/operator names remain non-bold.
- Latin matrix names are uppercase bold upright and consistently disambiguated; matrix entries use `$[\mathbf{A}]_{n,m}$` with the correct full matrix symbol and index order. No superseded matrix or entry notation remains in editable prose, equations, or appendices, and unrelated scalars and vector components remain intact.
- Hadamard products consistently use `\odot` in editable text and formulas, with matching notation definitions; stars or other symbols with unrelated meanings remain intact.
- Check ordinary bold leads for a space before the body. In Chinese contribution subitems, use `）**：` without spaces around the colon.
- Every theorem, proposition, lemma, corollary, fact, remark, definition, and similar result uses an ordinary localized bold lead and is not enclosed in `\boxed`, a Markdown blockquote, an HTML container, or a table merely for emphasis. Every associated formula display closes before its proof. Each `**Proof:**` or localized `**证明：**` starts a standalone, non-indented Markdown paragraph at column 1 and is preceded by a blank line; no proof label occurs inside display math, a blockquote, list, table, or HTML container.
- Every display equation copied from the PDF has the right symbols, subscripts, superscripts, norms, constraints, and equation number.
- Every translated or repaired section has been checked against the exact PDF source span from its heading to the next same-or-higher-level heading.
- Paragraph count and order in each translated or repaired section are consistent with the source after removing only boilerplate, headers, footers, and line-wrap artifacts.
- Cross-page and cross-column section boundaries were checked when the source span touches a page break, column break, display equation, figure/table/algorithm float, or heading.
- No source explanatory prose immediately before or after display equations was silently omitted.
- The final prose sentence before the next heading in the PDF appears in the Markdown unless it is boilerplate.
- Every source footnote, page-bottom note, sidenote, margin note, or corner note has a matching inline `<sup>注 n</sup>` callout and exactly one `> **注 n：** ...` annotation block in Chinese Markdown; no note is silently omitted or duplicated.
- Every source footnote or margin note block appears at the end of the smallest matching section or subsection, before the next same-or-higher-level heading; no Markdown footnote definitions such as `[^1]:` remain.
- If the optional dimension/domain pass was enabled, every first defining equation in the paper—not only the optimization formulation—places its inferable membership at the end of the same defining right-hand side; no separate membership-only formula or duplicated left-hand variable remains.
- Figure and table captions are present even when images are omitted.
- Every Markdown image path resolves to an existing final asset.
- Every final asset is referenced from Markdown or intentionally retained as a support file; remove temporary contact sheets and raw/rendered extraction folders unless the user asked to keep them.
- A full final-asset contact sheet has been inspected after cropping or re-cropping; questionable, same-page/same-batch, and systematically affected crops were opened individually as needed.
- Final figure/table crops include the intended original PDF caption/title and do not include unrelated neighboring body text.
- Final algorithm/procedure crops exist for every `Algorithm`, `Procedure`, `Scheme`, or pseudocode float in the PDF and include the complete original visual block; no algorithm float has been replaced by only a Markdown list.
- Every complete framed prompt has a direct PDF-cropped asset, is referenced at the correct Markdown location, includes its full title/body/border, and is not redundantly transcribed unless the user requested editable text.
- Caption text-block bounds were checked for any crop that had a clipped, wrapped, or very tight caption.
- Final table screenshots are direct crops from rendered source PDF pages, not regenerated images from Markdown/OCR/text.
- No non-article boilerplate remains, including accepted-version notices, publication-status banners, pasted-document/source markers, IEEE Xplore download authorization lines, permission footers, or `Citation information: DOI ...` lines attached to those notices.
- No end-of-paper author biographies, profile headshots, pasted/source wrapper comments, or tool-generated wrapper text remain unless explicitly requested.
- No unresolved labels remain, such as `fig:...`, `eq:...`, `Alg:...`, `table...`, `sec:...`, `[@...]`, `data-reference`, `<figure>`, or `<embed>`.
- For English manuscript extraction, scan for mojibake from encoding errors, especially `閳`, `锟`, `鈥`, `�`, broken checkmarks, and malformed accented words.
- Render or parse the final Markdown once when feasible, for example with `pandoc paper.md -t html --mathjax`, to catch malformed Markdown/math before delivering.
- Temporary raw extraction folders, rendered page images, and bbox helper files have been removed unless the user asked to keep them.
- Full-translation work used the section ledger to verify every in-scope source section and appendix; no section was accepted from a summary-level draft without source-span comparison.
- For a new conversion, the package folder, PDF basename, Markdown basename, and asset-folder name are based on the same sanitized authoritative paper title rather than the source PDF stem, DOI, repository identifier, or download filename. The PDF is named `<paper-title>.pdf`, the translation is named `<paper-title>.<language>.md`, both are siblings in the fresh package, and neither file remains outside the package.
