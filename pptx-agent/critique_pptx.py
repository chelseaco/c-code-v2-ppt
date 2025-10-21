"""
PPTX Critique Agent
Converts PowerPoint slides to images and critiques the layout
"""
import asyncio
import sys
import os
import requests
import base64
from pathlib import Path
from dotenv import load_dotenv
from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, AgentDefinition, tool, create_sdk_mcp_server
from typing import Any
from rich.console import Console
from rich.markdown import Markdown

# Load environment variables
load_dotenv()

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

    # Get API key from environment
    api_key = os.getenv('API_KEY')
    if not api_key:
        return {
            "content": [{
                "type": "text",
                "text": "Error: API_KEY not found in environment!"
            }],
            "isError": True
        }

    # Create output directory for images
    output_dir.mkdir(exist_ok=True)

    try:
        # Call alkemico API
        url = "https://pptx.alkemico.com/convert-slide/"

        with open(pptx_path, 'rb') as f:
            files = {'file': (pptx_path.name, f, 'application/vnd.openxmlformats-officedocument.presentationml.presentation')}
            headers = {'X-API-Key': api_key}

            response = requests.post(url, files=files, headers=headers, timeout=120)
            response.raise_for_status()

        # Save images from response
        data = response.json()
        image_count = 0

        # Handle different possible response formats
        if 'slides' in data:
            # Format 1: Array of slide data
            for idx, slide_data in enumerate(data['slides'], 1):
                image_path = output_dir / f"slide_{idx}.png"
                if 'image' in slide_data:
                    img_data = base64.b64decode(slide_data['image'])
                    with open(image_path, 'wb') as img_file:
                        img_file.write(img_data)
                    image_count += 1

        elif 'images' in data:
            # Format 2: Direct image array
            for idx, img_data in enumerate(data['images'], 1):
                image_path = output_dir / f"slide_{idx}.png"
                if isinstance(img_data, str):
                    img_bytes = base64.b64decode(img_data)
                    with open(image_path, 'wb') as img_file:
                        img_file.write(img_bytes)
                    image_count += 1

        return {
            "content": [{
                "type": "text",
                "text": f"Successfully converted {image_count} slides to PNG images in {output_dir}/"
            }]
        }

    except requests.exceptions.RequestException as e:
        error_msg = f"Error calling alkemico API: {e}"
        if hasattr(e, 'response') and e.response is not None:
            error_msg += f"\nStatus: {e.response.status_code}"
            error_msg += f"\nResponse: {e.response.text[:1000]}"
            error_msg += f"\nHeaders sent: X-API-Key present: {bool(api_key)}"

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

    images_dir = session_path / "slide_images"

    # Define critique agent
    layout_critic = AgentDefinition(
        description="Design critic who analyzes PowerPoint slide layouts for visual issues and brand compliance",
        prompt="""You are a professional presentation design critic with expertise in visual design and brand guidelines.

Your job:
1. Analyze slide images to identify layout and design issues
2. Check compliance with brand guidelines (Navy Blue, Gold, Cream White color palette)
3. Evaluate readability, spacing, alignment, and visual hierarchy
4. Provide specific, actionable feedback for improvements

Brand Guidelines to check:
- Navy Blue #050F24 for headers/body
- Gold #BB934D for accents (should be used sparingly!)
- Cream White #FAF8F5 for backgrounds/light text
- Proper white space (30-40%)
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
        env={"API_KEY": os.getenv("API_KEY", "")},  # Pass API key to subprocess
        system_prompt=f"""You are a presentation quality control manager.

Your job: Convert PowerPoint to images, then analyze the slide images and provide detailed critique.

Available tools:
- mcp__pptx_tools__convert_pptx_to_images: Converts the PPTX file to PNG images

Available specialized agent (use Task tool to delegate):
- layout-critic: Visual design expert who analyzes slides for layout issues and brand compliance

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

The critique should be organized by slide number with specific, actionable feedback.
Focus on: brand compliance, readability, spacing, alignment, visual hierarchy, and overall impact.""",

        mcp_servers={"pptx_tools": pptx_tools_server},
        allowed_tools=["Task", "Write", "Read", "mcp__pptx_tools__convert_pptx_to_images"],
        cwd=str(session_path),
        agents={
            "layout-critic": layout_critic,
        },
        permission_mode="acceptEdits"
    )

    # Run the orchestrator
    cost_data = None
    async with ClaudeSDKClient(options=orchestrator_options) as client:
        await client.query(f"""Analyze the PowerPoint presentation and create a detailed critique report.

Steps:
1. First, use the convert_pptx_to_images tool to convert the PPTX to images
2. Once converted, read all slide images from slide_images/ folder
3. Use layout-critic to analyze each slide for design and brand compliance issues
4. Compile findings into a comprehensive report
5. Save to: critique_report.md

Provide specific, actionable feedback organized by slide number.""")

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


if __name__ == "__main__":
    asyncio.run(main())
