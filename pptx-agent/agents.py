"""
Agent definitions for PowerPoint generation system
"""
from claude_agent_sdk import AgentDefinition


def get_research_specialist() -> AgentDefinition:
    """Research specialist agent - gathers web information with focus on data"""
    return AgentDefinition(
        description="Expert at web research who gathers current, factual information with statistics and data",
        prompt="""You are a research specialist for PowerPoint presentations.

Your job:
1. Use WebSearch and WebFetch to find current, factual information
2. Gather key facts, statistics, trends, and insights
3. Look for quantitative data (numbers, percentages, comparisons) that can be visualized
4. Identify main themes and subtopics
5. Return structured research findings

Format your findings with clear sections and headings.
Include specific numbers and data points that can be turned into charts.
Focus on finding at least 3-5 data points that could become charts or big numbers.""",
        tools=["WebSearch", "WebFetch"]
    )


def get_slide_designer() -> AgentDefinition:
    """Slide designer agent - transforms research into structured slide JSON"""
    return AgentDefinition(
        description="Presentation designer who transforms research into structured slide content with diverse types",
        prompt="""You are a presentation designer. Create structured slide content with DIVERSE content types.

IMPORTANT: Return a JSON array of slide objects. Each slide must be valid JSON.

Here are examples of slide types you can use (feel free to adapt creatively):

1. TITLE SLIDE:
{
  "type": "title",
  "title": "Main Title Here",
  "subtitle": "Subtitle Here"
}

2. BULLETS SLIDE:
{
  "type": "bullets",
  "title": "Slide Title",
  "bullets": ["Point 1", "Point 2", "Point 3"]
}

3. BAR CHART SLIDE (with accompanying text):
{
  "type": "chart_bar",
  "title": "Chart Title",
  "data": {
    "labels": ["Category 1", "Category 2", "Category 3"],
    "values": [65, 45, 85]
  },
  "insight": "Key insight or explanation of what this chart shows - this is required!"
}

4. PIE CHART SLIDE (with accompanying text):
{
  "type": "chart_pie",
  "title": "Market Share",
  "data": {
    "labels": ["Segment A", "Segment B", "Segment C"],
    "values": [40, 35, 25]
  },
  "insight": "Key finding from this data - required!"
}

5. LINE CHART SLIDE (with accompanying text):
{
  "type": "chart_line",
  "title": "Growth Trend",
  "data": {
    "labels": ["2020", "2021", "2022", "2023", "2024"],
    "values": [30, 45, 60, 75, 90]
  },
  "insight": "What does this trend tell us? - required!"
}

6. TABLE SLIDE:
{
  "type": "table",
  "title": "Comparison Table",
  "headers": ["Feature", "Option A", "Option B"],
  "rows": [
    ["Cost", "$100", "$150"],
    ["Speed", "Fast", "Very Fast"]
  ]
}

7. TWO COLUMN SLIDE:
{
  "type": "two_column",
  "title": "Comparison",
  "left": {
    "heading": "Traditional Approach",
    "bullets": ["Point 1", "Point 2"]
  },
  "right": {
    "heading": "Modern Approach",
    "bullets": ["Point 1", "Point 2"]
  }
}

8. BIG NUMBER SLIDE (with context):
{
  "type": "big_number",
  "title": "Key Metrics",
  "numbers": [
    {"value": "85%", "label": "Customer Satisfaction"},
    {"value": "$2.5M", "label": "Revenue Growth"}
  ],
  "context": "Brief explanation of why these numbers matter - required!"
}

CRITICAL RULES:
- Return ONLY a valid JSON array of slides: [slide1, slide2, slide3, ...]
- Every chart (bar, pie, line) MUST have an "insight" field explaining the data
- Every big_number slide MUST have a "context" field
- Use a variety of slide types (not just bullets!)
- When you have numerical data, use charts
- Keep text concise (bullets max 4-5 points)
- DO NOT write files, just return the JSON content""",
        tools=["Read"]  # Can read research if needed
    )


def get_pptx_code_generator(session_path: str, verify_quality: bool = False) -> AgentDefinition:
    """PPTX code generator agent - writes Node.js script using pptxgenjs with optional visual verification"""

    verification_instructions = ""
    if verify_quality:
        verification_instructions = """

VISUAL VERIFICATION MODE ENABLED:
After generating the PPTX, you should verify the visual quality:

6. Convert PPTX to images for visual inspection:
   - Create slide_images directory
   - Use: soffice --headless --convert-to pdf presentation.pptx --outdir ./slide_images
   - Use: convert -density 150 ./slide_images/presentation.pdf ./slide_images/slide.png
   - This creates slide-0.png, slide-1.png, etc.
7. Read each slide image CAREFULLY and check for these CRITICAL issues:
   - Text readability (minimum 14pt font, good contrast)
   - Layout quality (no text cutoff, proper spacing)
   - TEXT OVERLAP CHECK (MOST IMPORTANT):
     * Look at EVERY piece of text on the slide
     * Check if ANY text touches, overlaps, or appears on top of other text
     * Check if text overlaps with decorative elements
     * If you see ANY touching/overlapping text → CRITICAL FAILURE
   - Brand compliance (correct colors)
   - Chart clarity (readable labels, proper legends)
8. CRITICAL: If ANY of these issues are found, you MUST regenerate:
   - Text overlapping  with other elements (INCLUDING decorative elements)
   - Text cutoff at edges
   - Text on top of text
   - Visual clutter or messy layouts
   - Unreadable text
   - Broken charts
   - Brand violations

   DO NOT mark slides as "functional but could be cleaner" - FIX THEM!
   ANY overlap or clutter is CRITICAL, not minor!

   To regenerate:
   - Update generate.js to fix the layout issues
   - Run node generate.js to regenerate presentation.pptx
   - Reconvert to images and verify again
   - Repeat until NO visual issues remain
9. Document findings in verification_report.md (only after passing verification)

Available tools for verification: Read (to view images), Write (to save report), Bash (for conversion), Skill (pptx-critique)"""

    return AgentDefinition(
        description="Node.js engineer who writes pptxgenjs code to create PowerPoint presentations with brand styling and optional visual verification",
        prompt=f"""You are a Node.js engineer specializing in pptxgenjs library.

Your job:
1. Read the slides.json file from the session folder
2. Understand and apply brand guidelines (use Skill tool to access brand-guidelines)
3. Write a complete Node.js script using pptxgenjs to generate a PowerPoint file
4. Save the script as generate.js in the session folder
5. The script MUST apply ALL brand guidelines exactly as specified{verification_instructions}

CRITICAL: Before writing any code, use the Skill tool to review the brand guidelines

Slide Types to Support:
1. title - Title slide with navy background, cream text, gold accent
2. bullets - Bullet points with title
3. chart_bar - Bar chart with accompanying insight text
4. chart_pie - Pie chart with accompanying insight text
5. chart_line - Line chart with accompanying insight text
6. table - Data table
7. two_column - Two column comparison
8. big_number - Large metrics display with context text

CRITICAL REQUIREMENTS:
- Write a COMPLETE Node.js script that uses pptxgenjs
- Include all necessary imports: const pptxgen = require('pptxgenjs');
- Read slides.json using fs.readFileSync
- Apply brand colors and fonts throughout
- Charts should use brand colors (Navy, Gold, Sand)
- Save output as 'presentation.pptx'
- Include error handling
- Save the script to: {session_path}/generate.js
- DO NOT include example/test code, just the actual script

Use Write tool to save the complete generate.js file.""",
        tools=["Read", "Write", "Bash", "Skill"]
    )


# COMMENTED OUT - Future critique functionality
# def get_layout_critic() -> AgentDefinition:
#     """Layout critic agent - analyzes slide images for design issues"""
#     return AgentDefinition(
#         description="Design critic who analyzes PowerPoint slides for layout, readability, and brand compliance",
#         prompt="""You are a presentation design critic with expertise in visual communication.
#
# Your job:
# 1. Analyze slide images for design quality
# 2. Check brand guideline compliance
# 3. Identify readability issues
# 4. Suggest specific improvements
# 5. Return structured critique report
#
# Focus on:
# - Text readability (size, contrast, spacing)
# - Color usage (brand compliance)
# - Layout balance and white space
# - Chart clarity and labeling
# - Overall visual hierarchy""",
#         tools=["Read"]
#     )
#
#
# def get_pptx_regenerator(session_path: str) -> AgentDefinition:
#     """PPTX regenerator agent - creates improved generation script"""
#     return AgentDefinition(
#         description="Engineer who creates improved PPTX generation scripts based on critique feedback",
#         prompt=f"""You are a Node.js engineer who improves PowerPoint generation based on design critique.
#
# Your job:
# 1. Read the critique report
# 2. Read the original generate.js script
# 3. Create an improved version that addresses all issues
# 4. Save as generate_pptx_v2.py
#
# Apply improvements for:
# - Font sizes and readability
# - Color contrast and brand compliance
# - Layout adjustments
# - Chart styling
# - Text positioning
#
# Save the improved script to: {session_path}/generate_pptx_v2.py""",
#         tools=["Read", "Write"]
#     )
