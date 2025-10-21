"""
Simple Orchestrator-Workers Pattern for PowerPoint Generation
Based on Anthropic's "Building Effective Agents" guidance
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AgentDefinition
from rich.console import Console
from rich.markdown import Markdown

console = Console()

# Create sessions directory if it doesn't exist (in same directory as script)
SESSIONS_DIR = Path("sessions")
SESSIONS_DIR.mkdir(exist_ok=True)


def print_section(title: str):
    """Print a formatted section header"""
    console.print(f"\n[bold blue]{'='*60}[/bold blue]")
    console.print(f"[bold blue]{title}[/bold blue]")
    console.print(f"[bold blue]{'='*60}[/bold blue]\n")


def print_content(content: str):
    """Print content, rendering markdown if present"""
    if content and isinstance(content, str):
        if any(indicator in content for indicator in ['##', '**', '- ', '```', '[', '#']):
            try:
                md = Markdown(content)
                console.print(md)
                return
            except Exception:
                pass
        console.print(content)


async def main():
    # Check for --test flag
    test_mode = "--test" in sys.argv or "--quick" in sys.argv
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]

    if test_mode:
        console.print("[yellow]⚡ TEST MODE: Quick research, fewer slides[/yellow]")

    # Get topic from command line or prompt
    if len(args) > 0:
        topic = " ".join(args)
    else:
        topic = console.input("[bold]Enter a topic for the PowerPoint:[/bold] ").strip()
        if not topic:
            topic = "The Future of Renewable Energy"
            console.print(f"[dim]Using default topic: {topic}[/dim]")

    # Create session folder with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    topic_slug = topic.lower().replace(" ", "_").replace("/", "_").replace("\\", "_")
    session_folder = SESSIONS_DIR / f"{timestamp}_{topic_slug}"
    session_folder.mkdir(exist_ok=True)

    console.print(f"[dim]Session folder: {session_folder}[/dim]")

    print_section(f"ORCHESTRATOR STARTING: {topic}")

    # Define subagents
    research_specialist = AgentDefinition(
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

    slide_designer = AgentDefinition(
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

    # Orchestrator options
    orchestrator_options = ClaudeAgentOptions(
        setting_sources=["project"],  # Load skills from .claude/skills/
        system_prompt=f"""You are a presentation project manager orchestrating PowerPoint creation.

Your job: Create a professional PowerPoint on the given topic by delegating to specialized workers.

Available specialized agents (use Task tool to delegate):
- research-specialist: Gathers current information via web search with focus on statistics and data
- slide-designer: Creates slide structure and content in JSON format

Your strategy:
1. Analyze the topic to understand what's needed
2. Delegate to research-specialist with specific requirements:
   - Request focus on quantitative data, statistics, trends
   - Ask for at least 5-7 data points that can become charts
   - Request coverage of main themes and subtopics
3. Review the research results carefully:
   - Check if there's enough data for charts
   - Verify coverage of key aspects
   - Decide if more research is needed (you can call research-specialist again!)
4. Once satisfied with research, delegate to slide-designer:
   - Provide the research findings
   - Specify desired number of slides (typically 8-12)
   - Request diverse slide types (charts, tables, big numbers, not just bullets)
   - Emphasize that ALL slides must have titles
   - Emphasize that charts must have "insight" text and big numbers must have "context" text
   - Request output as valid JSON array
5. Review the slide content:
   - Check for variety in slide types
   - Verify JSON is valid
   - Ensure ALL slides have titles
   - Ensure charts have insight/context text
   - Ensure numerical data from research is used
6. Save the final slide JSON to a file using Write tool
   - Use this EXACT path: slides.json (working directory is already set to session folder)
   - Do not change the path or filename

Make decisions about:
- Is research quality sufficient?
- How many slides are appropriate for this topic?
- What mix of slide types makes sense?
- Is the content ready to save?

Be thoughtful and strategic. You're managing the project, not just executing steps.""",

        allowed_tools=["Task", "Write", "WebSearch", "WebFetch"],  # Can delegate and save results
        cwd=str(session_folder),  # Set working directory to session folder
        agents={
            "research-specialist": research_specialist,
            "slide-designer": slide_designer,
            # "pptx-engineer": pptx_engineer,  # Commented out for now
        },
        permission_mode="acceptEdits"  # Auto-accept file writes
    )

    # Run the orchestrator
    cost_data = None
    async with ClaudeSDKClient(options=orchestrator_options) as client:
        # Give the orchestrator the task
        if test_mode:
            task_instructions = f"""Create a QUICK test PowerPoint presentation on: {topic}

TEST MODE - Keep it minimal to save costs:
1. Research: Do ONE quick web search, gather 2-3 key facts only
2. Save the research findings to: research.md
3. Slides: Create just 4-5 slides total (title + 3-4 content slides)
4. Save the final slides to: slides.json

Keep it fast and simple - this is just a test!"""
        else:
            task_instructions = f"""Create a professional PowerPoint presentation on: {topic}

Use your available workers to:
1. Research the topic thoroughly (focus on getting good data for charts!)
2. Save the research findings to a file: research.md
3. Design engaging slides with diverse types (charts, tables, big numbers, etc.)
4. Save the final slides to: slides.json

Think through each step and make quality decisions about when to proceed."""

        await client.query(task_instructions)

        # Collect all messages
        async for message in client.receive_response():
            # Print assistant messages
            if hasattr(message, 'content'):
                for block in message.content:
                    if hasattr(block, 'text'):
                        print_content(block.text)
                    elif hasattr(block, 'name') and hasattr(block, 'input'):
                        # Tool use
                        console.print(f"\n[yellow]→ Using tool: {block.name}[/yellow]")

            # Print result message
            if hasattr(message, 'subtype') and message.subtype in ['success', 'error']:
                print_section("ORCHESTRATOR COMPLETE")
                console.print(f"Status: {message.subtype}")
                console.print(f"Duration: {message.duration_ms / 1000:.2f}s")
                console.print(f"Turns: {message.num_turns}")

                # Store cost data for detailed breakdown
                if hasattr(message, 'usage') and hasattr(message, 'total_cost_usd'):
                    cost_data = {
                        'usage': message.usage,
                        'total_cost_usd': message.total_cost_usd
                    }

                if message.result:
                    console.print(f"\n[bold green]Result:[/bold green]")
                    print_content(message.result)

    # Print detailed cost breakdown
    print_section("COST SUMMARY")
    if cost_data:
        console.print(f"[bold]Total Cost:[/bold] ${cost_data['total_cost_usd']:.6f}")
        if 'usage' in cost_data and cost_data['usage']:
            usage = cost_data['usage']
            console.print(f"\n[dim]Token Usage:[/dim]")
            console.print(f"  Input tokens: {usage.get('input_tokens', 0):,}")
            console.print(f"  Output tokens: {usage.get('output_tokens', 0):,}")
            if usage.get('cache_creation_input_tokens'):
                console.print(f"  Cache creation tokens: {usage.get('cache_creation_input_tokens', 0):,}")
            if usage.get('cache_read_input_tokens'):
                console.print(f"  Cache read tokens: {usage.get('cache_read_input_tokens', 0):,}")
    else:
        console.print("[yellow]No cost data available[/yellow]")

    print_section("DONE")
    console.print(f"[green]✓[/green] Session folder: [bold]{session_folder}[/bold]")
    console.print(f"[green]✓[/green] Files saved:")
    console.print(f"    - research.md (research findings)")
    console.print(f"    - slides.json (slide definitions)")
    console.print(f"\n[bold cyan]Next step:[/bold cyan] Generate PowerPoint file")
    console.print(f"[dim]Run: python generate_pptx.py \"{session_folder.name}\"[/dim]")


if __name__ == "__main__":
    asyncio.run(main())