"""
PPTX Generator Script
Takes a session folder with slides.json and generates a PowerPoint file using pptxgenjs
"""
import asyncio
import sys
import json
from pathlib import Path
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AgentDefinition
from rich.console import Console
from rich.markdown import Markdown

console = Console()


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
    # Get session folder from command line or prompt
    if len(sys.argv) > 1:
        session_path = Path(sys.argv[1])
        # If path doesn't exist and doesn't start with "sessions/", try adding it
        if not session_path.exists() and not str(session_path).startswith("sessions/"):
            sessions_dir = Path("sessions")
            session_path = sessions_dir / sys.argv[1]
    else:
        session_input = console.input("[bold]Enter path to session folder:[/bold] ").strip()
        if not session_input:
            # Default to most recent session
            sessions_dir = Path("sessions")
            sessions = sorted(sessions_dir.glob("20*"), reverse=True)
            if sessions:
                session_path = sessions[0]
                console.print(f"[dim]Using most recent session: {session_path}[/dim]")
            else:
                console.print("[red]No sessions found![/red]")
                return
        else:
            session_path = Path(session_input)
            # If path doesn't exist and doesn't start with "sessions/", try adding it
            if not session_path.exists() and not str(session_path).startswith("sessions/"):
                sessions_dir = Path("sessions")
                session_path = sessions_dir / session_input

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

    print_section("PPTX GENERATOR STARTING")

    # Define PPTX code generator agent
    pptx_code_generator = AgentDefinition(
        description="Node.js engineer who writes pptxgenjs code to create PowerPoint presentations with brand styling",
        prompt=f"""You are a Node.js engineer specializing in pptxgenjs library.

Your job:
1. Read the slides.json file from the session folder
2. Write a complete Node.js script using pptxgenjs to generate a PowerPoint file
3. Save the script as generate.js in the session folder
4. The script should apply brand guidelines and create all slide types

Use the brand guidelines to style the pptx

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
        tools=["Read", "Write"]
    )

    # Orchestrator options
    orchestrator_options = ClaudeAgentOptions(
        system_prompt=f"""You are a PowerPoint generation orchestrator.

Your job: Generate a PowerPoint file from an existing slides.json file.

Available specialized agent (use Task tool to delegate):
- pptx-code-generator: Writes Node.js code using pptxgenjs to create the PowerPoint

Session folder: {session_path}
Slides JSON: {slides_json_path}

Your strategy:
1. Delegate to pptx-code-generator to create the Node.js script:
   - Provide context about the slides.json structure
   - Request generation of complete pptxgenjs code
   - Emphasize brand styling requirements
   - Request saving to {session_path}/generate.js
2. Review the generated code for completeness
3. Execute the Node.js script using Bash tool:
   - cd to session folder: {session_path}
   - Run: node generate.js
   - This will create presentation.pptx
4. Report success or any errors

Make decisions about:
- Is the generated code complete and correct?
- Are all slide types properly handled?
- Is brand styling properly applied?
- Did the script execute successfully?

Be thorough and ensure the PowerPoint is created successfully.""",

        setting_sources=["project"],  # Load skills from .claude/skills/
        allowed_tools=["Task", "Bash", "Read"],
        cwd=str(session_path),
        agents={
            "pptx-code-generator": pptx_code_generator,
        },
        permission_mode="acceptEdits"
    )

    # Run the orchestrator
    cost_data = None
    async with ClaudeSDKClient(options=orchestrator_options) as client:
        # Give the orchestrator the task
        await client.query(f"""Generate a PowerPoint presentation from the slides.json in this session folder.

Steps:
1. Use pptx-code-generator to create a Node.js script (generate.js) that uses pptxgenjs
2. Review the generated code
3. Execute the script to create presentation.pptx

Session folder: {session_path}
Slides to convert: {len(slides_data)} slides

Ensure all brand styling is properly applied!""")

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
                print_section("PPTX GENERATOR COMPLETE")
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
    console.print(f"[green]✓[/green] Session folder: [bold]{session_path}[/bold]")
    console.print(f"[green]✓[/green] Check for:")
    console.print(f"    - generate.js (Node.js script)")
    console.print(f"    - presentation.pptx (PowerPoint file)")


if __name__ == "__main__":
    asyncio.run(main())