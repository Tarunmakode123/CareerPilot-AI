"""
Discovery and introspection script for the Travel Search MCP Server.

Connects via langchain-mcp-adapters MultiServerMCPClient, introspects available
tools and their JSON schemas, executes a live sample search (Indore -> Goa),
and saves the raw responses to the fixtures/ directory.
"""

import os
import sys
import json
import asyncio
from pathlib import Path

# Add project root and src to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT))

from langchain_mcp_adapters.client import MultiServerMCPClient


async def discover_and_extract() -> None:
    """Connects to MCP travel server, dumps tool schemas, and saves fixtures."""
    fixtures_dir = PROJECT_ROOT / "fixtures"
    fixtures_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("Connecting to Travel Search MCP Server via MultiServerMCPClient...")
    print("=" * 60)

    # Set up child process environment with full pythonpath
    server_env = dict(os.environ)
    server_env["PYTHONPATH"] = f"{str(PROJECT_ROOT / 'src')};{str(PROJECT_ROOT)}"
    server_env["PYTHONUNBUFFERED"] = "1"

    # Configure stdio connection to travel server
    client = MultiServerMCPClient(
        connections={
            "travel": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-u", str(PROJECT_ROOT / "mcp_servers" / "travel_server.py")],
                "cwd": str(PROJECT_ROOT),
                "env": server_env,
            }
        }
    )

    tools = await client.get_tools()
    print(f"\nDiscovered {len(tools)} tools from Travel MCP Server:")
    tool_map = {}
    tools_schema_info = []

    for tool in tools:
        tool_map[tool.name] = tool
        info = {
            "name": tool.name,
            "description": tool.description,
            "args_schema": tool.args,
        }
        tools_schema_info.append(info)
        print(f"\nTool: {tool.name}")
        print(f"Description: {tool.description}")
        print(f"Args Schema: {json.dumps(tool.args, indent=2)}")

    # Save introspection schema to fixtures
    schema_file = fixtures_dir / "travel_tools_schema.json"
    with open(schema_file, "w", encoding="utf-8") as f:
        json.dump(tools_schema_info, f, indent=2)
    print(f"\nSaved tools schema introspection to {schema_file}")

    # 1. Run live sample flight search (Indore -> Goa)
    print("\n" + "=" * 60)
    print("Invoking search_flights for Indore -> Goa...")
    print("=" * 60)
    flight_tool = tool_map.get("search_flights")
    if not flight_tool:
        raise RuntimeError("search_flights tool not found in server tools")

    flight_result = await flight_tool.ainvoke({
        "origin": "Indore",
        "destination": "Goa",
        "departure_date": "2025-01-15",
    })

    # Unpack tool result content
    if isinstance(flight_result, str):
        try:
            flight_data = json.loads(flight_result)
        except json.JSONDecodeError:
            flight_data = flight_result
    else:
        flight_data = flight_result

    flights_file = fixtures_dir / "flights_indore_goa.json"
    with open(flights_file, "w", encoding="utf-8") as f:
        json.dump(flight_data, f, indent=2)
    print(f"Saved {len(flight_data) if isinstance(flight_data, list) else 1} flight records to {flights_file}")

    # 2. Run live sample hotel search (Goa, 3 nights)
    print("\n" + "=" * 60)
    print("Invoking search_hotels for Goa (3 nights)...")
    print("=" * 60)
    hotel_tool = tool_map.get("search_hotels")
    if not hotel_tool:
        raise RuntimeError("search_hotels tool not found in server tools")

    hotel_result = await hotel_tool.ainvoke({
        "location": "Goa",
        "check_in_date": "2025-01-15",
        "check_out_date": "2025-01-18",
        "nights": 3,
    })

    if isinstance(hotel_result, str):
        try:
            hotel_data = json.loads(hotel_result)
        except json.JSONDecodeError:
            hotel_data = hotel_result
    else:
        hotel_data = hotel_result

    hotels_file = fixtures_dir / "hotels_goa.json"
    with open(hotels_file, "w", encoding="utf-8") as f:
        json.dump(hotel_data, f, indent=2)
    print(f"Saved {len(hotel_data) if isinstance(hotel_data, list) else 1} hotel records to {hotels_file}")

    print("\n" + "=" * 60)
    print("Discovery and fixture extraction complete!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(discover_and_extract())
