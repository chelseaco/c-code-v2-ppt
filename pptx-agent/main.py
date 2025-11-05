"""
Simple CLI Entry Point for PowerPoint Generation System
Default behavior: Run full pipeline (research → design → generate PPTX)
"""
import asyncio
import sys
from orchestrator import run_full_pipeline
from utils import console


async def main():
    """
    Simple CLI entry point
    Runs the full pipeline by default: research → design → generate PPTX
    """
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

    # Run full pipeline
    await run_full_pipeline(topic, test_mode)


if __name__ == "__main__":
    asyncio.run(main())
