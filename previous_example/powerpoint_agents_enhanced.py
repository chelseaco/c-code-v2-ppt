import anyio
import json
import sys
from claude_agent_sdk import query, ClaudeAgentOptions
from rich.console import Console
from rich.markdown import Markdown
from pathlib import Path

console = Console()

def extract_text(message):
    """Extract text content from various message types"""
    if isinstance(message, str):
        return message

    if isinstance(message, list):
        texts = []
        for item in message:
            if hasattr(item, 'text'):
                texts.append(item.text)
            elif isinstance(item, dict) and 'text' in item:
                texts.append(item['text'])
        return " ".join(texts) if texts else ""

    if hasattr(message, 'result'):
        return message.result

    if hasattr(message, 'text'):
        return message.text

    if hasattr(message, 'content'):
        content = message.content
        if isinstance(content, str):
            return content
        elif isinstance(content, list):
            return extract_text(content)

    if isinstance(message, dict):
        if 'text' in message:
            return message['text']
        elif 'content' in message:
            return extract_text(message['content'])
        elif 'result' in message:
            return message['result']

    return ""

def print_content(content):
    """Print content, rendering markdown if present"""
    if content and isinstance(content, str):
        if any(indicator in content for indicator in ['##', '**', '- ', '```', '[', '#']):
            try:
                md = Markdown(content)
                console.print(md)
                return
            except:
                pass
        print(content)

async def research_agent(topic: str):
    """Agent 2: Research and gather information about the topic"""
    print(f"\n=== RESEARCH AGENT: Investigating '{topic}' ===\n")

    options = ClaudeAgentOptions(
        system_prompt="""You are a research specialist for PowerPoint presentations.
        Your job is to:
        1. Use web search to find current, factual information about the topic
        2. Gather key facts, statistics, trends, and insights
        3. Identify main themes and subtopics
        4. Look for quantitative data that can be visualized (numbers, percentages, comparisons)
        5. Return structured research findings that can be used for slides

        Format your findings as clear sections with headings.
        Include specific numbers and data points that can be turned into charts.
        DO NOT write files - just return the research content.""",
        allowed_tools=["WebSearch", "WebFetch"]
    )

    results = []
    cost_data = None
    async for message in query(
        prompt=f"""Research the topic: {topic}

        Provide:
        - Key facts and statistics WITH NUMBERS (percentages, amounts, growth rates)
        - Main themes and concepts
        - Important trends or developments with quantitative data
        - Notable examples or case studies
        - Comparisons and data that can be visualized

        Structure your findings clearly for presentation slides.
        Return all research as text - DO NOT write to files.

        Make sure to include plenty of numerical data that can be turned into charts!""",
        options=options
    ):
        content = extract_text(message)
        if content:
            print_content(content)
            results.append(content)

        if hasattr(message, 'usage') and hasattr(message, 'total_cost_usd'):
            cost_data = {
                'usage': message.usage,
                'total_cost_usd': message.total_cost_usd
            }

    return " ".join(results), cost_data

async def slide_markdown_creator_agent(research_data: str, topic: str, num_slides: int = 8):
    """Agent 3: Transform research into structured slide markdown with diverse content types"""
    print(f"\n=== SLIDE MARKDOWN CREATOR: Designing slides for '{topic}' ===\n")

    options = ClaudeAgentOptions(
        system_prompt="""You are a presentation designer. Create structured slide content with DIVERSE content types.

        Use this extended markdown format to specify different slide types:

        ## SLIDE TYPE: TITLE
        ```yaml
        title: Main Title Here
        subtitle: Subtitle Here
        ```

        ## SLIDE TYPE: BULLETS
        ```yaml
        title: Slide Title
        bullets:
          - Point 1
          - Point 2
          - Point 3
        ```

        ## SLIDE TYPE: CHART_BAR
        ```yaml
        title: Chart Title
        chart_type: bar
        data:
          labels: ["Category 1", "Category 2", "Category 3"]
          values: [65, 45, 85]
        description: Brief description of what the chart shows
        ```

        ## SLIDE TYPE: CHART_PIE
        ```yaml
        title: Market Share
        chart_type: pie
        data:
          labels: ["Segment A", "Segment B", "Segment C"]
          values: [40, 35, 25]
        description: Distribution breakdown
        ```

        ## SLIDE TYPE: CHART_LINE
        ```yaml
        title: Growth Trend
        chart_type: line
        data:
          labels: ["2020", "2021", "2022", "2023", "2024"]
          values: [30, 45, 60, 75, 90]
        description: Year over year growth
        ```

        ## SLIDE TYPE: TABLE
        ```yaml
        title: Comparison Table
        table:
          headers: ["Feature", "Option A", "Option B"]
          rows:
            - ["Cost", "$100", "$150"]
            - ["Speed", "Fast", "Very Fast"]
            - ["Quality", "Good", "Excellent"]
        ```

        ## SLIDE TYPE: TWO_COLUMN
        ```yaml
        title: Comparison
        left_column:
          heading: "Traditional Approach"
          bullets:
            - Point 1
            - Point 2
        right_column:
          heading: "Modern Approach"
          bullets:
            - Point 1
            - Point 2
        ```

        ## SLIDE TYPE: BIG_NUMBER
        ```yaml
        title: Key Metric
        big_numbers:
          - number: "85%"
            label: "Customer Satisfaction"
          - number: "$2.5M"
            label: "Revenue Growth"
          - number: "10x"
            label: "Performance Improvement"
        ```

        Guidelines:
        - Use a variety of slide types (not just bullets!)
        - When you have numerical data, use charts
        - Use tables for comparisons
        - Use two-column layouts for pros/cons or before/after
        - Use big numbers for key metrics and statistics
        - Keep text concise
        - Every slide should be separated by "---"

        IMPORTANT: Return the markdown content as text. DO NOT write to files.""",
        allowed_tools=[]  # No tools needed, just generate content
    )

    slide_content = []
    cost_data = None
    async for message in query(
        prompt=f"""Based on this research about '{topic}':

{research_data}

Create {num_slides} slides using DIVERSE slide types. Include:

1. Title slide
2. {num_slides - 4} content slides using VARIED types:
   - At least 2 CHART slides (bar, pie, or line charts with actual data from research)
   - At least 1 TABLE slide (for comparisons)
   - At least 1 TWO_COLUMN slide (for pros/cons or comparisons)
   - At least 1 BIG_NUMBER slide (highlighting key statistics)
   - 1-2 BULLET slides (but keep these minimal!)
3. Key takeaways slide
4. Thank you / conclusion slide

Use the YAML format shown in the examples above for each slide type.
Make sure to extract numerical data from the research to create meaningful charts.

Return ONLY the markdown content - do not write to files.
Separate each slide with "---"

Example structure:
## SLIDE TYPE: TITLE
```yaml
title: {topic}
subtitle: A Comprehensive Overview
```
---
## SLIDE TYPE: CHART_BAR
```yaml
title: Market Growth
chart_type: bar
data:
  labels: ["Q1", "Q2", "Q3", "Q4"]
  values: [45, 62, 78, 95]
description: Quarterly performance showing 110% growth
```
---
... continue with more varied slide types ...""",
        options=options
    ):
        content = extract_text(message)
        if content:
            print_content(content)
            slide_content.append(content)

        if hasattr(message, 'usage') and hasattr(message, 'total_cost_usd'):
            cost_data = {
                'usage': message.usage,
                'total_cost_usd': message.total_cost_usd
            }

    return " ".join(slide_content), cost_data

async def pptx_generator_agent(markdown_file: str, topic: str):
    """Agent 4: Generate PowerPoint using pptxgenjs with support for charts, tables, and layouts"""
    print(f"\n=== PPTX GENERATOR: Creating PowerPoint file ===\n")

    options = ClaudeAgentOptions(
        system_prompt="""You are a PowerPoint generation specialist using pptxgenjs.

        Your job is to:
        1. Read the markdown file with slide content in YAML format
        2. Create a Node.js script using pptxgenjs library
        3. Parse each slide type and create appropriate PowerPoint slides:
           - TITLE: Large centered title and subtitle
           - BULLETS: Title with bullet points
           - CHART_BAR: Bar chart with data
           - CHART_PIE: Pie chart with data
           - CHART_LINE: Line chart with data
           - TABLE: Formatted table
           - TWO_COLUMN: Two-column layout
           - BIG_NUMBER: Large numbers with labels
        4. Apply professional styling and layout
        5. Generate the .pptx file

        Use pptxgenjs chart API:
        - slide.addChart(pres.ChartType.bar, data, options)
        - slide.addChart(pres.ChartType.pie, data, options)
        - slide.addChart(pres.ChartType.line, data, options)
        - slide.addTable(tableData, options)

        Use clean, professional design with good spacing and readable fonts.

        IMPORTANT: You MUST write the Node.js script and execute it.""",
        allowed_tools=["Read", "Write", "Bash"]
    )

    cost_data = None
    async for message in query(
        prompt=f"""Create a PowerPoint presentation for '{topic}':

1. Read the markdown file '{markdown_file}' which contains slides in YAML format
2. Create a Node.js script 'generate_pptx.js' that:

   a) Requires pptxgenjs:
   ```javascript
   const pptxgen = require("pptxgenjs");
   const fs = require("fs");
   const yaml = require("js-yaml"); // You may need to parse YAML or do string parsing

   let pres = new pptxgen();
   pres.layout = "LAYOUT_WIDE";
   pres.author = "AI Presentation Generator";
   ```

   b) Reads and parses the markdown file to extract slide definitions

   c) For each slide type, create appropriate PowerPoint content:

   **TITLE slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.background = {{ color: "1F4E78" }};
   slide.addText(title, {{
     x: 0.5, y: 2.5, w: 9, h: 1.5,
     fontSize: 44, bold: true, color: "FFFFFF", align: "center"
   }});
   slide.addText(subtitle, {{
     x: 0.5, y: 4, w: 9, h: 0.8,
     fontSize: 24, color: "FFFFFF", align: "center"
   }});
   ```

   **BULLETS slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{
     x: 0.5, y: 0.5, w: 9, h: 0.8,
     fontSize: 32, bold: true, color: "1F4E78"
   }});
   slide.addText(bullets, {{
     x: 1, y: 1.8, w: 8, h: 3.5,
     fontSize: 18, bullet: true, color: "333333"
   }});
   ```

   **CHART_BAR slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{
     x: 0.5, y: 0.5, w: 9, h: 0.8,
     fontSize: 32, bold: true, color: "1F4E78"
   }});

   let chartData = [{{
     name: "Data",
     labels: labels, // from YAML
     values: values  // from YAML
   }}];

   slide.addChart(pres.ChartType.bar, chartData, {{
     x: 1, y: 1.5, w: 8, h: 4,
     barDir: "col",
     chartColors: ["1F4E78", "4472C4", "5B9BD5", "70AD47"],
     showValue: true,
     valAxisMaxVal: Math.max(...values) * 1.2
   }});
   ```

   **CHART_PIE slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{...}});

   let chartData = labels.map((label, i) => ({{
     name: label,
     labels: [label],
     values: [values[i]]
   }}));

   slide.addChart(pres.ChartType.pie, chartData, {{
     x: 2, y: 1.5, w: 6, h: 4,
     showPercent: true,
     showValue: true,
     chartColors: ["1F4E78", "4472C4", "5B9BD5", "70AD47", "FFC000", "C55A11"]
   }});
   ```

   **CHART_LINE slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{...}});

   let chartData = [{{
     name: "Trend",
     labels: labels,
     values: values
   }}];

   slide.addChart(pres.ChartType.line, chartData, {{
     x: 1, y: 1.5, w: 8, h: 4,
     lineDataSymbol: "circle",
     lineDataSymbolSize: 8,
     showValue: true,
     chartColors: ["1F4E78"]
   }});
   ```

   **TABLE slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{...}});

   let tableData = [
     headers,  // from YAML
     ...rows   // from YAML
   ];

   slide.addTable(tableData, {{
     x: 1, y: 1.5, w: 8, h: 4,
     border: {{ pt: 1, color: "1F4E78" }},
     fill: {{ color: "F2F2F2" }},
     color: "333333",
     fontSize: 14,
     align: "center",
     valign: "middle"
   }});
   ```

   **TWO_COLUMN slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{...}});

   // Left column
   slide.addText(leftHeading, {{ x: 0.5, y: 1.5, w: 4, h: 0.5, fontSize: 20, bold: true }});
   slide.addText(leftBullets, {{ x: 0.5, y: 2, w: 4, h: 3, fontSize: 16, bullet: true }});

   // Right column
   slide.addText(rightHeading, {{ x: 5.5, y: 1.5, w: 4, h: 0.5, fontSize: 20, bold: true }});
   slide.addText(rightBullets, {{ x: 5.5, y: 2, w: 4, h: 3, fontSize: 16, bullet: true }});
   ```

   **BIG_NUMBER slide:**
   ```javascript
   let slide = pres.addSlide();
   slide.addText(title, {{...}});

   bigNumbers.forEach((item, idx) => {{
     let xPos = 1 + (idx * 3);
     slide.addText(item.number, {{
       x: xPos, y: 2, w: 2.5, h: 1,
       fontSize: 48, bold: true, color: "1F4E78", align: "center"
     }});
     slide.addText(item.label, {{
       x: xPos, y: 3, w: 2.5, h: 0.5,
       fontSize: 14, color: "666666", align: "center"
     }});
   }});
   ```

   d) Save with:
   ```javascript
   pres.writeFile({{ fileName: '{topic.replace(" ", "_")}.pptx' }})
     .then(() => console.log('PowerPoint created successfully!'))
     .catch(err => console.error('Error:', err));
   ```

3. Run the script with: node generate_pptx.js

Make sure to:
- Parse the YAML blocks from the markdown file
- Handle all slide types appropriately
- Apply consistent, professional styling
- Actually WRITE the file and RUN the node command!
- Handle errors gracefully""",
        options=options
    ):
        content = extract_text(message)
        if content:
            print_content(content)

        if hasattr(message, 'usage') and hasattr(message, 'total_cost_usd'):
            cost_data = {
                'usage': message.usage,
                'total_cost_usd': message.total_cost_usd
            }

    return cost_data

async def orchestrator_agent(topic: str, num_slides: int = 10):
    """Agent 1: Orchestrate the entire PowerPoint creation workflow"""
    print(f"\n{'='*60}")
    print(f"ENHANCED POWERPOINT ORCHESTRATOR STARTING")
    print(f"Topic: {topic}")
    print(f"Number of slides: {num_slides}")
    print(f"{'='*60}")

    costs = {}

    # Sanitize topic for filename
    safe_topic = topic.replace(" ", "_").replace("/", "_").replace("\\", "_")
    markdown_file = f"slides_{safe_topic}.md"

    # Step 1: Research
    print("\n[ORCHESTRATOR] Step 1/4: Initiating research phase...")
    research_data, research_costs = await research_agent(topic)
    costs['research'] = research_costs

    if not research_data:
        print("\n[ERROR] No research data returned!")
        return

    # Step 2: Create slide markdown with diverse content
    print("\n[ORCHESTRATOR] Step 2/4: Creating diverse slide content...")
    slide_markdown, markdown_costs = await slide_markdown_creator_agent(research_data, topic, num_slides)
    costs['markdown'] = markdown_costs

    if not slide_markdown:
        print("\n[ERROR] No slide markdown returned!")
        return

    # Step 3: Save markdown to file (orchestrator does this to ensure it happens)
    print(f"\n[ORCHESTRATOR] Step 3/4: Saving markdown to {markdown_file}...")
    try:
        with open(markdown_file, 'w', encoding='utf-8') as f:
            f.write(slide_markdown)
        print(f"[ORCHESTRATOR] ✓ Markdown saved successfully to {markdown_file}")
    except Exception as e:
        print(f"[ORCHESTRATOR] ✗ Error saving markdown: {e}")
        return

    # Step 4: Generate PowerPoint with charts and tables
    print("\n[ORCHESTRATOR] Step 4/4: Generating enhanced PowerPoint file...")
    pptx_costs = await pptx_generator_agent(markdown_file, topic)
    costs['pptx'] = pptx_costs

    # Print cost summary
    print(f"\n{'='*60}")
    print("COST SUMMARY")
    print(f"{'='*60}")

    total_cost = 0.0

    for agent_name, agent_costs in costs.items():
        if agent_costs:
            print(f"\n{agent_name.title()} Agent:")
            print(f"  Cost: ${agent_costs.get('total_cost_usd', 0.0):.6f}")
            if 'usage' in agent_costs:
                usage = agent_costs['usage']
                print(f"  Input tokens: {usage.get('input_tokens', 0):,}")
                print(f"  Output tokens: {usage.get('output_tokens', 0):,}")
                if 'cache_read_input_tokens' in usage:
                    print(f"  Cache read tokens: {usage.get('cache_read_input_tokens', 0):,}")
            total_cost += agent_costs.get('total_cost_usd', 0.0)

    print(f"\nTotal Cost: ${total_cost:.6f}")

    print(f"\n{'='*60}")
    print("ENHANCED POWERPOINT CREATION COMPLETE")
    print(f"Markdown file: {markdown_file}")
    print(f"PowerPoint file: {safe_topic}.pptx")
    print(f"{'='*60}\n")

async def main():
    # Get topic from command line or use default
    if len(sys.argv) > 1:
        topic = " ".join(sys.argv[1:])
    else:
        print("No topic provided. Usage: python powerpoint_agents_enhanced.py <topic>")
        topic = input("Enter a topic for the PowerPoint: ").strip()
        if not topic:
            topic = "Artificial Intelligence in Healthcare"

    # Number of slides (more to accommodate diverse content)
    num_slides = 10  # Default

    # Run the orchestrator
    await orchestrator_agent(topic, num_slides)

if __name__ == "__main__":
    anyio.run(main)