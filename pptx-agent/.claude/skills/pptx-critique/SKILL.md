# PPTX Visual Verification Skill

This skill provides tools and guidelines for converting PowerPoint presentations to images for visual quality verification.

## Conversion Tools

### Method 1: Using LibreOffice + ImageMagick (Recommended)

**Step 1: Convert PPTX to PDF**
```bash
soffice --headless --convert-to pdf presentation.pptx --outdir ./slide_images
```

**Step 2: Convert PDF to PNG images**
```bash
convert -density 150 ./slide_images/presentation.pdf ./slide_images/slide.png
```

This generates: `slide-0.png`, `slide-1.png`, `slide-2.png`, etc.

### Method 2: Direct PNG conversion (if supported)

```bash
soffice --headless --convert-to png presentation.pptx --outdir ./slide_images
```

### Method 3: Using Python pptx + Pillow (fallback)

If LibreOffice is not available, you can use the Anthropic API to read the PPTX directly.

## What to Check During Visual Verification

When reviewing slide images, check for:

### Brand Compliance
- [ ] Correct brand colors used
- [ ] Proper fonts applied
- [ ] Logo placement (if applicable)
- [ ] Consistent styling across slides

### Readability
- [ ] Font size minimum 14pt for body text
- [ ] Good contrast between text and background
- [ ] No text cutoff at edges [IMPORTANT]
- [ ] No text overlap with other elements [VERY IMPORTANT]

### Layout Quality
- [ ] Adequate white space
- [ ] Proper alignment
- [ ] Visual hierarchy clear
- [ ] No cluttered slides
- [ ] Maximum 4-5 bullet points per slide 

### Charts & Data Visualization
- [ ] Chart labels readable
- [ ] Legend visible and clear
- [ ] Data points distinguishable
- [ ] Axis labels present
- [ ] Colors provide good contrast

### Overall Polish
- [ ] No spelling errors visible
- [ ] Consistent spacing
- [ ] Professional appearance
- [ ] All content fits on slides

## When to Regenerate

**MUST REGENERATE** if you find any of these critical issues:
- **Text overlap**: Any text overlapping with other elements or decorations
- **Text cutoff**: Any text cut off at slide edges
- **Unreadable text**: Text too small (< 14pt) or poor contrast
- **Broken charts**: Missing data, illegible labels, or broken layouts
- **Brand violations**: Wrong colors, incorrect fonts, background boxes
- **Visual clutter**: Overlapping elements, messy layouts, confusing presentation

**Document but accept** only for truly minor issues:
- Slight spacing variations that don't affect readability
- Minor alignment differences (< 0.1 inch)

**Important**: When in doubt about visual quality, REGENERATE. It's better to fix issues now than deliver poor quality.

## Verification Workflow

1. Generate presentation.pptx
2. Create slide_images directory
3. Convert PPTX to images
4. Read and analyze each slide image
5. Document any issues found
6. Decide: Accept as-is or regenerate with fixes
7. If regenerating, update the Node.js script and run again