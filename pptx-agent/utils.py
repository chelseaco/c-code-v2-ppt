"""
Shared utilities for PowerPoint generation system
"""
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


def print_cost_summary(cost_data: dict = None):
    """Print detailed cost breakdown"""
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


async def collect_messages(client):
    """
    Collect messages from Claude SDK client and yield them.
    Returns cost_data when complete.
    """
    cost_data = None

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

    return cost_data
