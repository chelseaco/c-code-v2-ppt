"""
PPTX Critique and Regeneration Agent
Converts PowerPoint slides to images, critiques the layout, and generates an improved version
"""
import asyncio
import sys
import os
import requests
from pathlib import Path
# from dotenv import load_dotenv
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AgentDefinition, tool, create_sdk_mcp_server
from typing import Any
from rich.console import Console
from rich.markdown import Markdown

# Load environment variables
# load_dotenv()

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


@tool(
    "convert_pptx_to_images",
    "Convert a PowerPoint file to PNG images using the alkemico API. Returns the number of slides converted.",
    {
        "pptx_path": str,  # Path to the PPTX file
        "output_dir": str  # Directory to save the images
    }
)
async def convert_pptx_to_images(args: dict[str, Any]) -> dict[str, Any]:
    """
    Convert PPTX to images using alkemico API
    """
    pptx_path = Path(args['pptx_path'])
    output_dir = Path(args['output_dir'])
    print(f"pptx_path {pptx_path}")
    print(f"output_dir {output_dir}")

    # Get API key from environment
    #api_key = os.getenv('API_KEY')


    # Create output directory for images
    output_dir.mkdir(exist_ok=True)

    try:
        # Call alkemico API (correct endpoint with plural 'slides')
        url = "https://pptx.alkemico.com/convert-slides/"

        with open(pptx_path, 'rb') as f:
            files = {'file': (pptx_path.name, f, 'application/vnd.openxmlformats-officedocument.presentationml.presentation')}
            headers = {'X-API-Key': "AQGKLUD4OqqYUCjo6hg35aP6paHigbsQ"}

            response = requests.post(url, files=files, headers=headers, timeout=120)
            response.raise_for_status()

        # Parse response - API returns URLs to images
        data = response.json()

        print(data)

        if 'images' not in data:
            return {
                "content": [{
                    "type": "text",
                    "text": f"Unexpected API response format: {data}"
                }],
                "isError": True
            }

        image_urls = data['images']
        session_id = data.get('session_id', 'unknown')

        # Download images from URLs
        image_count = 0
        for idx, img_url in enumerate(image_urls, 1):
            image_path = output_dir / f"slide_{idx}.png"

            # Download image from URL
            img_response = requests.get(img_url, timeout=30)
            img_response.raise_for_status()

            with open(image_path, 'wb') as img_file:
                img_file.write(img_response.content)
            image_count += 1

        return {
            "content": [{
                "type": "text",
                "text": f"Successfully converted {image_count} slides to PNG images in {output_dir}/ (session: {session_id})"
            }]
        }

    except requests.exceptions.RequestException as e:
        error_msg = f"Error calling alkemico API: {e}"
        if hasattr(e, 'response') and e.response is not None:
            error_msg += f"\nStatus: {e.response.status_code}"
            error_msg += f"\nResponse: {e.response.text[:1000]}"
            error_msg += f"\nHeaders sent: X-API-Key present"

        return {
            "content": [{
                "type": "text",
                "text": error_msg
            }],
            "isError": True
        }

    except Exception as e:
        return {
            "content": [{
                "type": "text",
                "text": f"Unexpected error: {e}"
            }],
            "isError": True
        }


async def main():


    # Get session folder from command line or prompt
    if len(sys.argv) > 1:
        session_path = Path(sys.argv[1])
        # If path doesn't exist and doesn't start with "sessions/", try adding it
        if not session_path.exists() and not str(session_path).startswith("sessions/"):
            session_path = Path("sessions") / sys.argv[1]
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
            if not session_path.exists() and not str(session_path).startswith("sessions/"):
                session_path = Path("sessions") / session_input

    # Validate session folder and PPTX file
    if not session_path.exists():
        console.print(f"[red]Session folder not found: {session_path}[/red]")
        return

    pptx_path = session_path / "presentation.pptx"
    if not pptx_path.exists():
        console.print(f"[red]presentation.pptx not found in: {session_path}[/red]")
        console.print(f"[yellow]Run generate_pptx.py first to create the PowerPoint file[/yellow]")
        return

    console.print(f"[dim]Found PPTX: {pptx_path}[/dim]")

    print_section("PPTX CRITIQUE AGENT STARTING")

    # Define critique agent
    layout_critic = AgentDefinition(
        description="Design critic who analyzes PowerPoint slide layouts for visual issues and brand compliance",
        prompt="""You are a professional presentation design critic with expertise in visual design and brand guidelines.

Your job:
1. Analyze slide images to identify layout and design issues
2. Check compliance with brand guidelines
3. Evaluate readability, spacing, alignment, and visual hierarchy
4. Provide specific, actionable feedback for improvements

Brand Guidelines to check:
- Max 4-5 bullets per slide
- Readable font sizes (min 14pt)
- No clutter

For each slide, provide:
1. Overall assessment (Good/Needs Work/Poor)
2. Specific issues found (if any)
3. Actionable recommendations
4. Brand compliance check

Be specific and constructive. Reference slide numbers.""",
        tools=["Read"]
    )

    # Define regenerator agent
    pptx_regenerator = AgentDefinition(
        description="PowerPoint regeneration specialist who creates improved presentation scripts based on critique feedback",
        prompt=f"""You are a PowerPoint generation specialist who improves presentations based on design critique.

Your job:
1. Read the critique_report.md to understand design issues
2. Read the original slides.json to see the slide structure
3. Create an improved generate_pptx_v2.py script that addresses the critique
4. The new script should fix layout issues while maintaining content

Key improvements to make:
- Adjust font sizes for readability
- Reduce bullet points if too many (max 4-5)
- Improve spacing and alignment
- Fix any brand guideline violations
- Maintain all chart data and insights

The generate_pptx_v2.py script should:
- Read slides.json
- Use pptxgenjs via Node.js (same approach as original)
- Apply brand guidelines from the skill
- Output to: presentation_v2.pptx
- Include all improvements from the critique

Available tools:
- Read: To read critique_report.md and slides.json
- Write: To create generate_pptx_v2.py

Current session: {session_path}
Files available:
- critique_report.md (design feedback)
- slides.json (original slide data)
- presentation.pptx (original presentation)

Create a complete, runnable Python script that generates an improved PowerPoint.""",
        tools=["Read", "Write"]
    )

    # Create MCP server with custom tool
    # Note: Passing positional arguments to work around SDK version issue
    pptx_tools_server = create_sdk_mcp_server(
        "pptx_tools",
        "1.0.0",
        [convert_pptx_to_images]
    )

    # Orchestrator options
    orchestrator_options = ClaudeAgentOptions(
        setting_sources=["project"],  # Load brand guidelines skill
        # env={
        #     "API_KEY": "AQGKLUD4OqqYUCjo6hg35aP6paHigbsQ",  # Pass alkemico API key
        # },
        system_prompt=f"""You are a presentation quality control and improvement manager.

Your job: Convert PowerPoint to images, analyze the slides, provide critique, then generate an improved version.

Available tools:
- mcp__pptx_tools__convert_pptx_to_images: Converts the PPTX file to PNG images
- Bash: Execute Python scripts

Available specialized agents (use Task tool to delegate):
- layout-critic: Visual design expert who analyzes slides for layout issues and brand compliance
- pptx-regenerator: PowerPoint specialist who creates improved generation scripts based on critique

PPTX file: {pptx_path}
Session folder: {session_path}

Your strategy:
1. Use mcp__pptx_tools__convert_pptx_to_images tool to convert the PPTX file:
   - pptx_path: {pptx_path}
   - output_dir: slide_images
2. Read the slide images from slide_images/ folder
3. Delegate to layout-critic for visual analysis of ALL slides
4. Compile the feedback into a comprehensive critique report
5. Save the report to: critique_report.md
6. Delegate to pptx-regenerator to create generate_pptx_v2.py that fixes issues
7. Execute generate_pptx_v2.py using Bash tool to create presentation_v2.pptx

The critique should be organized by slide number with specific, actionable feedback.
Focus on: brand compliance, readability, spacing, alignment, visual hierarchy, and overall impact.""",

        mcp_servers={"pptx_tools": pptx_tools_server},
        allowed_tools=["Task", "Write", "Read", "Bash", "mcp__pptx_tools__convert_pptx_to_images"],
        cwd=str(session_path),
        agents={
            "layout-critic": layout_critic,
            "pptx-regenerator": pptx_regenerator,
        },
        permission_mode="acceptEdits"
    )

    # Run the orchestrator
    cost_data = None
    async with ClaudeSDKClient(options=orchestrator_options) as client:
        await client.query(f"""Analyze the PowerPoint presentation, create a critique report, then generate an improved version.

Complete workflow:
1. Convert PPTX to images using convert_pptx_to_images tool
2. Read all slide images from slide_images/ folder
3. Delegate to layout-critic to analyze each slide for design and brand compliance issues
4. Compile findings into comprehensive critique report
5. Save critique to: critique_report.md
6. Delegate to pptx-regenerator to create generate_pptx_v2.py that fixes the issues
7. Execute generate_pptx_v2.py using Bash to generate presentation_v2.pptx

Provide specific, actionable feedback and ensure the v2 presentation addresses all critique points.""")

        # Collect all messages
        async for message in client.receive_response():
            # Print assistant messages
            if hasattr(message, 'content'):
                for block in message.content:
                    if hasattr(block, 'text'):
                        print_content(block.text)
                    elif hasattr(block, 'name') and hasattr(block, 'input'):
                        console.print(f"\n[yellow]→ Using tool: {block.name}[/yellow]")

            # Print result message
            if hasattr(message, 'subtype') and message.subtype in ['success', 'error']:
                print_section("CRITIQUE COMPLETE")
                console.print(f"Status: {message.subtype}")
                console.print(f"Duration: {message.duration_ms / 1000:.2f}s")
                console.print(f"Turns: {message.num_turns}")

                # Store cost data
                if hasattr(message, 'usage') and hasattr(message, 'total_cost_usd'):
                    cost_data = {
                        'usage': message.usage,
                        'total_cost_usd': message.total_cost_usd
                    }

                if message.result:
                    console.print(f"\n[bold green]Result:[/bold green]")
                    print_content(message.result)

    # Print cost breakdown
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
    console.print(f"    - slide_images/ (converted slide images)")
    console.print(f"    - critique_report.md (design feedback)")
    console.print(f"    - generate_pptx_v2.py (improved generation script)")
    console.print(f"    - presentation_v2.pptx (improved presentation)")


if __name__ == "__main__":
    asyncio.run(main())
