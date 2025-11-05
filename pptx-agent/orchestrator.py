"""
Unified Orchestrator for PowerPoint Generation System
Supports multiple execution modes: research, generate, full_pipeline
"""
import asyncio
import sys
import json
from pathlib import Path
from datetime import datetime
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions

from agents import get_research_specialist, get_slide_designer, get_pptx_code_generator
from utils import print_section, print_content, print_cost_summary, collect_messages, console


# Create sessions directory if it doesn't exist
SESSIONS_DIR = Path(__file__).parent / "sessions"
SESSIONS_DIR.mkdir(exist_ok=True)


async def run_research_and_design(topic: str, test_mode: bool = False):
    """
    Mode 1: Research + Slide Design
    Creates research.md and slides.json in a new session folder
    """
    # Create session folder with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    topic_slug = topic.lower().replace(" ", "_").replace("/", "_").replace("\\", "_")
    session_folder = SESSIONS_DIR / f"{timestamp}_{topic_slug}"
    session_folder.mkdir(exist_ok=True)

    console.print(f"[dim]Session folder: {session_folder}[/dim]")
    print_section(f"ORCHESTRATOR STARTING: {topic}")

    # Define agents
    research_specialist = get_research_specialist()
    slide_designer = get_slide_designer()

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

        allowed_tools=["Task", "Write", "WebSearch", "WebFetch", "Skill"],  # Skill tool enables access to .claude/skills/
        cwd=str(session_folder),
        agents={
            "research-specialist": research_specialist,
            "slide-designer": slide_designer,
        },
        permission_mode="acceptEdits"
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
        cost_data = await collect_messages(client)

    # Print detailed cost breakdown
    print_cost_summary(cost_data)

    print_section("DONE")
    console.print(f"[green]✓[/green] Session folder: [bold]{session_folder}[/bold]")
    console.print(f"[green]✓[/green] Files saved:")
    console.print(f"    - research.md (research findings)")
    console.print(f"    - slides.json (slide definitions)")
    console.print(f"\n[bold cyan]Next step:[/bold cyan] Generate PowerPoint file")
    console.print(f"[dim]Run: python orchestrator.py generate \"{session_folder.name}\"[/dim]")

    return session_folder


async def run_generate_pptx(session_path: Path, verify_quality: bool = False):
    """
    Mode 2: Generate PPTX
    Takes an existing session folder with slides.json and generates presentation.pptx

    Args:
        session_path: Path to the session folder
        verify_quality: If True, enables visual verification after generation
    """
    # Validate session folder
    if not session_path.exists():
        console.print(f"[red]Session folder not found: {session_path}[/red]")
        return

    slides_json_path = session_path / "slides.json"
    if not slides_json_path.exists():
        console.print(f"[red]slides.json not found in: {session_path}[/red]")
        return

    # Read slides.json
    console.print(f"[dim]Reading slides from: {slides_json_path}[/dim]")
    with open(slides_json_path, 'r') as f:
        slides_data = json.load(f)

    console.print(f"[green]✓[/green] Loaded {len(slides_data)} slides")
    if verify_quality:
        console.print("[yellow]⚙ Visual verification enabled[/yellow]")
    print_section("PPTX GENERATOR STARTING")

    # Define PPTX code generator agent with optional verification
    pptx_code_generator = get_pptx_code_generator(str(session_path), verify_quality=verify_quality)

    # Build verification instructions if enabled
    verification_strategy = ""
    if verify_quality:
        verification_strategy = """
5. IMPORTANT - Visual Verification (enabled):
   - The pptx-code-generator agent has verification capability enabled
   - After it generates the PPTX, it MUST perform visual verification
   - It will convert PPTX to images and check quality
   - It will document findings in verification_report.md
   - It may regenerate if critical issues are found
   - DO NOT skip verification - it's required when enabled"""

    # Orchestrator options
    orchestrator_options = ClaudeAgentOptions(
        system_prompt=f"""You are a PowerPoint generation orchestrator.

Your job: Generate a PowerPoint file from an existing slides.json file{' with visual verification' if verify_quality else ''}.

Available specialized agent (use Task tool to delegate):
- pptx-code-generator: Writes Node.js code using pptxgenjs to create the PowerPoint{' (has verification enabled)' if verify_quality else ''}

Session folder: {session_path}
Slides JSON: {slides_json_path}
Verification enabled: {verify_quality}

Your strategy:
1. Delegate to pptx-code-generator to create the Node.js script:
   - IMPORTANT: Tell the agent to read .claude/skills/brand-guidelines/SKILL.md FIRST
   - Provide context about the slides.json structure
   - Request generation of complete pptxgenjs code that follows ALL brand guidelines
   - Emphasize critical requirements: NO background boxes, two-column chart layouts, correct colors
   - Request saving to {session_path}/generate.js
2. Review the generated code for completeness and brand guideline compliance
3. Execute the Node.js script using Bash tool:
   - cd to session folder: {session_path}
   - Run: node generate.js
   - This will create presentation.pptx
4. Report success or any errors{verification_strategy}

Make decisions about:
- Is the generated code complete and correct?
- Are all slide types properly handled?
- Is brand styling properly applied?
- Did the script execute successfully?
{'- Was visual verification completed?' if verify_quality else ''}

Be thorough and ensure the PowerPoint is created successfully{' and verified' if verify_quality else ''}.""",

        setting_sources=["project"],  # Load skills from .claude/skills/
        allowed_tools=["Task", "Bash", "Read", "Write", "Skill"],  # Write needed for verification_report.md
        cwd=str(session_path),
        agents={
            "pptx-code-generator": pptx_code_generator,
        },
        permission_mode="acceptEdits"
    )

    # Build verification task if enabled
    verification_task = ""
    if verify_quality:
        verification_task = """
4. CRITICAL: Perform visual verification (this is REQUIRED):
   - The agent will convert presentation.pptx to images
   - It will analyze each slide for quality issues
   - It will create verification_report.md with findings
   - Make sure verification is completed before finishing"""

    # Run the orchestrator
    cost_data = None
    async with ClaudeSDKClient(options=orchestrator_options) as client:
        # Give the orchestrator the task
        await client.query(f"""Generate a PowerPoint presentation from the slides.json in this session folder{' WITH VISUAL VERIFICATION' if verify_quality else ''}.

Steps:
1. Use pptx-code-generator to create a Node.js script (generate.js) that uses pptxgenjs
2. Review the generated code
3. Execute the script to create presentation.pptx{verification_task}

Session folder: {session_path}
Slides to convert: {len(slides_data)} slides
Verification required: {verify_quality}

Ensure all brand styling is properly applied{' and verify the visual quality' if verify_quality else ''}!""")

        cost_data = await collect_messages(client)

    # Print detailed cost breakdown
    print_cost_summary(cost_data)

    print_section("DONE")
    console.print(f"[green]✓[/green] Session folder: [bold]{session_path}[/bold]")
    console.print(f"[green]✓[/green] Check for:")
    console.print(f"    - generate.js (Node.js script)")
    console.print(f"    - presentation.pptx (PowerPoint file)")


async def run_full_pipeline(topic: str, test_mode: bool = False, verify_quality: bool = False):
    """
    Mode 3: Full Pipeline
    Research → Design → Generate PPTX (all in one go)

    Args:
        topic: The presentation topic
        test_mode: If True, creates a minimal test presentation
        verify_quality: If True, enables visual verification after generation
    """
    # Step 1: Research and design
    session_folder = await run_research_and_design(topic, test_mode)

    # Step 2: Generate PPTX with optional verification
    print_section("CONTINUING TO PPTX GENERATION")
    await run_generate_pptx(session_folder, verify_quality=verify_quality)


# COMMENTED OUT - Future critique functionality
# async def run_critique(session_path: Path):
#     """
#     Mode 4: Critique and Improve (FUTURE)
#     Takes an existing presentation.pptx and creates an improved version
#     """
#     # Validate session folder
#     if not session_path.exists():
#         console.print(f"[red]Session folder not found: {session_path}[/red]")
#         return
#
#     pptx_path = session_path / "presentation.pptx"
#     if not pptx_path.exists():
#         console.print(f"[red]presentation.pptx not found in: {session_path}[/red]")
#         return
#
#     # Implementation here...
#     pass


async def main():
    """
    Main entry point for orchestrator
    Parses command line arguments and routes to appropriate mode
    """
    # Parse arguments
    if len(sys.argv) < 2:
        console.print("[red]Usage:[/red]")
        console.print("  python orchestrator.py research \"topic\"")
        console.print("  python orchestrator.py generate sessions/20250105_topic")
        console.print("  python orchestrator.py full \"topic\"")
        # console.print("  python orchestrator.py critique sessions/20250105_topic  # (future)")
        return

    mode = sys.argv[1].lower()
    test_mode = "--test" in sys.argv or "--quick" in sys.argv
    verify_mode = "--verify" in sys.argv

    if test_mode:
        console.print("[yellow]⚡ TEST MODE: Quick research, fewer slides[/yellow]")
    if verify_mode:
        console.print("[yellow]⚙ VERIFY MODE: Visual quality check enabled[/yellow]")

    if mode == "research":
        # Research + design only
        if len(sys.argv) < 3:
            console.print("[red]Usage: python orchestrator.py research \"topic\"[/red]")
            return
        topic = " ".join(sys.argv[2:]).replace("--test", "").replace("--quick", "").replace("--verify", "").strip()
        await run_research_and_design(topic, test_mode)

    elif mode == "generate":
        # Generate PPTX from existing session
        if len(sys.argv) < 3:
            console.print("[red]Usage: python orchestrator.py generate sessions/20250105_topic [--verify][/red]")
            return
        session_input = sys.argv[2]
        session_path = Path(session_input)
        # If path doesn't exist and doesn't start with "sessions/", try adding it
        if not session_path.exists() and not str(session_path).startswith("sessions"):
            session_path = SESSIONS_DIR / session_input
        await run_generate_pptx(session_path, verify_quality=verify_mode)

    elif mode == "full":
        # Full pipeline: research → design → generate
        if len(sys.argv) < 3:
            console.print("[red]Usage: python orchestrator.py full \"topic\" [--test] [--verify][/red]")
            return
        topic = " ".join(sys.argv[2:]).replace("--test", "").replace("--quick", "").replace("--verify", "").strip()
        await run_full_pipeline(topic, test_mode, verify_quality=verify_mode)

    # COMMENTED OUT - Future critique functionality
    # elif mode == "critique":
    #     # Critique existing presentation
    #     if len(sys.argv) < 3:
    #         console.print("[red]Usage: python orchestrator.py critique sessions/20250105_topic[/red]")
    #         return
    #     session_input = sys.argv[2]
    #     session_path = Path(session_input)
    #     if not session_path.exists() and not str(session_path).startswith("sessions"):
    #         session_path = SESSIONS_DIR / session_input
    #     await run_critique(session_path)

    else:
        console.print(f"[red]Unknown mode: {mode}[/red]")
        console.print("[yellow]Available modes: research, generate, full[/yellow]")
        # console.print("[yellow]Available modes: research, generate, full, critique[/yellow]")


if __name__ == "__main__":
    asyncio.run(main())
