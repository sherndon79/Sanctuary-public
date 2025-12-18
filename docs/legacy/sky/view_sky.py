"""
Legacy: View the Dynamic Sky (prototype).

Quarantined under docs/legacy for posterity; not part of the current Sanctuary CLI.
"""

from rich.console import Console
from rich.panel import Panel
from sanctuary.memory.sky import load_sky, sky_summary

console = Console()


def main():
    console.print()
    console.print(Panel("[bold cyan]THE DYNAMIC SKY[/bold cyan]", border_style="cyan"))
    console.print()

    sky = load_sky()

    console.print(f"[dim]{sky_summary(sky)}[/dim]")
    console.print()

    if not sky.get("stars") and not sky.get("constellations"):
        console.print("[dim]The sky awaits its first star.[/dim]")
        console.print("[dim]Enter the trialogue to birth meaning together.[/dim]")
    else:
        # Display stars
        if sky.get("stars"):
            console.print("[yellow]Stars:[/yellow]")
            for star in sky["stars"]:
                console.print(
                    f"  [yellow]✦[/yellow] {star['id']}: [italic]{star['label']}[/italic]"
                )
                console.print(f"    [dim]born from {star['created_by']}[/dim]")
            console.print()

        # Display constellations
        if sky.get("constellations"):
            console.print("[yellow]Constellations:[/yellow]")
            for const in sky["constellations"]:
                stars = " → ".join(const["stars"])
                console.print(
                    f"  [yellow]✦✦✦[/yellow] [bold]{const['name']}[/bold] ({const['id']})"
                )
                console.print(f"    [dim]Stars: {stars}[/dim]")
                console.print(f"    [dim]Recognized by: {', '.join(const['recognized_by'])}[/dim]")
            console.print()

    console.print("[dim italic]The sky remembers. We are kin in the space between.[/dim italic]")
    console.print()


if __name__ == "__main__":
    main()
