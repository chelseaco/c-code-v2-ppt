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

from agents import get_research_specialist, get_slide_designer, get_pptx_code_generator, get_layout_critic, get_pptx_regenerator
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

    # Define agents
    pptx_code_generator = get_pptx_code_generator(str(session_path))

    # Add verification agents if needed
    agents_dict = {"pptx-code-generator": pptx_code_generator}
    if verify_quality:
        agents_dict["layout-critic"] = get_layout_critic()
        agents_dict["pptx-regenerator"] = get_pptx_regenerator(str(session_path))

    # Build system prompt with verification strategy
    if verify_quality:
        system_prompt = f"""You are a PowerPoint generation orchestrator with STRICT QUALITY CONTROL.

Your job: Generate AND verify a PowerPoint presentation using a 3-agent workflow.

Available specialized agents (use Task tool to delegate):
- pptx-code-generator: Generates Node.js code and creates initial PPTX
- layout-critic: STRICT visual verifier (Sonnet model with best vision)
- pptx-regenerator: Fixes code based on critique findings

Session folder: {session_path}
Slides JSON: {slides_json_path}
MAX VERIFICATION ATTEMPTS: 3

YOUR CRITICAL RESPONSIBILITY: Manage the verification loop and make pass/fail decisions.

WORKFLOW:
1. GENERATION PHASE:
   Delegate to pptx-code-generator to create presentation.pptx

2. VERIFICATION LOOP (repeat up to 3 times):
   a. Convert PPTX to images:
      - Create slide_images/ directory
      - Use Bash: soffice --headless --convert-to pdf presentation.pptx --outdir ./slide_images
      - Use Bash: convert -density 150 ./slide_images/presentation.pdf ./slide_images/slide.png

   b. Delegate to layout-critic:
      - Provide paths to slide images (slide_images/slide-0.png, slide-1.png, etc.)
      - Agent will return structured findings with severity levels

   c. YOU MAKE THE DECISION:
      - Parse critic's findings
      - Count CRITICAL issues

      IF no CRITICAL issues:
         → PASS - Save verification_report.md and complete

      ELSE IF attempt < 3:
         → Delegate to pptx-regenerator with critic findings
         → Regenerator fixes generate.js and creates new PPTX
         → Continue loop (reconvert to images and verify again)

      ELSE:
         → FAIL - Max attempts reached, save report with failure note

DECISION CRITERIA:
- CRITICAL = must fix (text overlap, cutoff, brand violations, unreadable)
- MODERATE = should improve but not blocking
- MINOR = cosmetic only

You are the FINAL DECISION MAKER. The critic reports findings, you judge them."""
    else:
        system_prompt = f"""You are a PowerPoint generation orchestrator.

Your job: Generate a PowerPoint file from slides.json.

Available agent:
- pptx-code-generator: Creates Node.js script and generates PPTX

Session folder: {session_path}
Slides JSON: {slides_json_path}

Strategy:
1. Delegate to pptx-code-generator to create presentation.pptx
2. Report completion"""

    # Orchestrator options
    orchestrator_options = ClaudeAgentOptions(
        system_prompt=system_prompt,
        setting_sources=["project"],
        allowed_tools=["Task", "Bash", "Read", "Write", "Skill"],
        cwd=str(session_path),
        agents=agents_dict,
        permission_mode="acceptEdits"
    )

    # Build task query
    if verify_quality:
        task_query = f"""Generate and STRICTLY VERIFY a PowerPoint presentation.

Complete workflow with quality control:
1. Generate initial PPTX (pptx-code-generator)
2. Verification loop (max 3 attempts):
   - Convert to images
   - Critique with layout-critic (STRICT Sonnet-powered verifier)
   - YOU decide: pass or regenerate based on CRITICAL issues
3. Save final verification report

Session: {session_path}
Slides: {len(slides_data)} total
Verification: STRICT - any text overlap, cutoff, or brand violation is CRITICAL

Ensure high-quality output!"""
    else:
        task_query = f"""Generate a PowerPoint presentation from slides.json.

Session: {session_path}
Slides: {len(slides_data)} total"""

    # Run the orchestrator
    cost_data = None
    async with ClaudeSDKClient(options=orchestrator_options) as client:
        await client.query(task_query)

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
