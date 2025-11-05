# Visual Verification Feature

The pptx-agent now includes an integrated visual verification capability, inspired by the [Anthropic PPTX skill](https://github.com/anthropics/skills/blob/main/document-skills/pptx/SKILL.md).

## Overview

Instead of having a separate critique agent, the **pptx-code-generator agent** now has the ability to:
1. Generate the PowerPoint file
2. Convert it to images for visual inspection
3. Self-critique the output for quality issues
4. Regenerate with improvements if critical issues are found

## How to Use

### Option 1: Generate with Verification (Existing Session)
```bash
cd pptx-agent
python orchestrator.py generate sessions/20250105_topic --verify
```

### Option 2: Full Pipeline with Verification (New Presentation)
```bash
cd pptx-agent
python main.py "Your Topic Here" --verify
# OR
python orchestrator.py full "Your Topic Here" --verify
```

### Option 3: Test Mode with Verification
```bash
python main.py "Quick Test Topic" --test --verify
```

## What Gets Verified

When `--verify` is enabled, the pptx-code-generator agent will:

1. **Convert PPTX to Images** using LibreOffice + ImageMagick:
   ```bash
   soffice --headless --convert-to pdf presentation.pptx --outdir ./slide_images
   convert -density 150 ./slide_images/presentation.pdf ./slide_images/slide.png
   ```

2. **Check Each Slide** for:
   - ✓ Brand guideline compliance (colors, fonts, max bullets)
   - ✓ Text readability (minimum 14pt, good contrast)
   - ✓ Layout quality (no text cutoff, proper spacing)
   - ✓ Chart clarity (readable labels, legends)
   - ✓ Overall polish (alignment, spacing, professionalism)

3. **Decide Next Steps**:
   - **Minor issues**: Document in `verification_report.md`, accept presentation as-is
   - **Critical issues**: Update `generate.js`, regenerate `presentation.pptx`, verify again

## Output Files

With verification enabled, you'll get:
- `presentation.pptx` - The final PowerPoint file
- `slide_images/` - Individual slide images (slide-0.png, slide-1.png, etc.)
- `verification_report.md` - Detailed quality assessment

## Skills Used

The feature leverages two skills:

### 1. brand-guidelines
Located in `.claude/skills/brand-guidelines/SKILL.md`
- Defines color palette (Navy #050F24, White #FAF8F5, Gold #BB934D)
- Typography rules (Marcellus headers, DM Sans body, 14pt minimum)
- Critical layout rules (no sub-backgrounds, proper chart layouts)

### 2. pptx-critique
Located in `.claude/skills/pptx-critique/SKILL.md`
- PPTX to image conversion instructions
- Quality checklist (brand, readability, layout, charts)
- Guidelines for when to regenerate vs. accept

## Architecture

```
┌─────────────────────────────────────────────────┐
│  Orchestrator (run_generate_pptx)               │
│  - Reads slides.json                            │
│  - Creates pptx-code-generator agent            │
│  - Passes verify_quality flag                   │
└───────────────┬─────────────────────────────────┘
                │
                ▼
┌─────────────────────────────────────────────────┐
│  pptx-code-generator Agent                      │
│  1. Read slides.json                            │
│  2. Access brand-guidelines skill               │
│  3. Generate generate.js (Node.js/pptxgenjs)    │
│  4. Execute: node generate.js                   │
│  5. [IF verify_quality=True]:                   │
│     a. Access pptx-critique skill               │
│     b. Convert PPTX → images                    │
│     c. Read & analyze each slide                │
│     d. Document findings                        │
│     e. Regenerate if critical issues found      │
└─────────────────────────────────────────────────┘
```

## Benefits Over Separate Critique Agent

1. **Integrated Workflow**: Single agent handles generation + verification
2. **Self-Improvement**: Agent can regenerate immediately if issues found
3. **Simpler**: No need to run separate critique script
4. **Optional**: Verification only happens when you use `--verify` flag
5. **Cost-Effective**: Skip verification for quick iterations

## Requirements

- **LibreOffice**: For PPTX → PDF conversion
  ```bash
  # macOS
  brew install --cask libreoffice

  # Ubuntu/Debian
  sudo apt-get install libreoffice
  ```

- **ImageMagick**: For PDF → PNG conversion
  ```bash
  # macOS
  brew install imagemagick

  # Ubuntu/Debian
  sudo apt-get install imagemagick
  ```

## Example Workflow

```bash
# 1. Create presentation with verification
python main.py "AI in Healthcare" --verify

# 2. Agent performs:
#    - Research on AI in Healthcare
#    - Design slides with charts/data
#    - Generate presentation.pptx
#    - Convert to images
#    - Visually inspect each slide
#    - Report findings or regenerate if needed

# 3. Check results
ls sessions/20250105_120000_ai_in_healthcare/
# → slides.json
# → generate.js
# → presentation.pptx
# → slide_images/
# → verification_report.md (if verification ran)
```

## When to Use --verify

✅ **Use verification when**:
- Creating final presentations for clients
- Need to ensure brand compliance
- Want quality assurance before delivery
- Making significant design changes

❌ **Skip verification when**:
- Quick iterations and drafts
- Testing content/structure only
- Cost/time is a concern
- You'll manually review anyway

## Future Enhancements

Potential improvements:
- [ ] Add --verify-strict flag for stricter quality standards
- [ ] Generate thumbnail grids (multi-slide overview)
- [ ] Export verification metrics to JSON
- [ ] Auto-fix common issues without regenerating
- [ ] Support for custom quality checklists