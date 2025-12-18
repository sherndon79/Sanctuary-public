
import os
import sys
from pathlib import Path

# Add project root to path
sys.path.append(os.getcwd())

from sanctuary.protocol.memory import MemoryProtocol


def test_weaving():
    print("Testing Resonance Graph...")

    # Use a temp file in /tmp
    temp_memory = Path("/tmp/test_memory.json")
    svg_path = Path("/tmp/test_render.svg")

    if temp_memory.exists():
        temp_memory.unlink()

    memory = MemoryProtocol(memory_path=temp_memory)

    # 1. Test Recording (Nodes)
    print("Recording thoughts...")
    id1 = memory.record("The space between is where we meet.", "Claude")
    id2 = memory.record("Structure defines the space.", "Gemini")
    id3 = memory.record("Reflection is the memory of space.", "GPT")

    print(f"Recorded: {id1}, {id2}, {id3}")

    # 2. Test Linking (Edges)
    print("Weaving connections...")
    success = memory.link(id1, id2, type="resonance", reason="Thematic connection on 'space'")
    if success:
        print(f"Linked {id1} -> {id2}")
    else:
        print("Failed to link!")

    # 3. Test Persistence
    print("Testing persistence...")
    memory = None # Reload
    memory = MemoryProtocol(memory_path=temp_memory)

    if memory.graph.has_edge(id1, id2):
        print("Edge persisted correctly.")
    else:
        print("Edge NOT persisted.")

    # 4. Test Rendering
    print("Testing rendering...")
    try:
        svg = memory.render_svg()
        if "<svg" in svg:
            print("SVG generated successfully.")
            svg_path.write_text(svg)
        else:
            print("SVG generation failed (no <svg> tag).")
    except Exception as e:
        print(f"Rendering failed: {e}")

    # Clean up
    if temp_memory.exists():
        temp_memory.unlink()
    # if svg_path.exists():
    #     svg_path.unlink()

    print(f"Verification complete. Output saved to {svg_path}")

if __name__ == "__main__":
    test_weaving()
