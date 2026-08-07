#!/usr/bin/env python3
import argparse
import json
import sys
import urllib.request
import urllib.error

# ANSI Color Codes for Premium Terminal UI
C_BLUE = "\033[1;34m"
C_CYAN = "\033[1;36m"
C_GREEN = "\033[1;32m"
C_YELLOW = "\033[1;33m"
C_MAGENTA = "\033[1;35m"
C_RED = "\033[1;31m"
C_BOLD = "\033[1m"
C_DIM = "\033[2m"
C_RESET = "\033[0m"

MCP_ENDPOINT = "https://mcp.trailhead.salesforce.com/mcp"

# Emojis for different Trailhead content types
TYPE_EMOJIS = {
    "MODULE": "🎒",
    "PROJECT": "🚀",
    "TRAIL": "🗺️",
    "TRAILMIX": "📚",
    "SUPERBADGE": "🏆",
    "LEARNINGPATH": "🛣️",
    "BADGE": "🎒",
}

def call_mcp_tool(method: str, params: dict) -> dict:
    """Executes a JSON-RPC request to the Trailhead MCP server."""
    req = urllib.request.Request(MCP_ENDPOINT)
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json, text/event-stream")
    
    payload = {
        "jsonrpc": "2.0",
        "method": method,
        "params": params,
        "id": 1
    }
    
    try:
        data = json.dumps(payload).encode("utf-8")
        with urllib.request.urlopen(req, data=data) as response:
            res_data = response.read().decode("utf-8")
            return json.loads(res_data)
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        try:
            return json.loads(err_body)
        except Exception:
            return {"error": {"code": e.code, "message": f"HTTP Error: {e.reason}"}}
    except Exception as e:
        return {"error": {"code": -32603, "message": f"Connection Error: {str(e)}"}}

def print_banner():
    """Prints a premium visual banner for the CLI."""
    banner = f"""
{C_CYAN}┌────────────────────────────────────────────────────────┐
│               ✨  Trailhead MCP CLI  ✨                 │
│      Ground your AI in Salesforce learning content      │
└────────────────────────────────────────────────────────┘{C_RESET}
"""
    print(banner)

def render_markdown(text: str):
    """Renders basic markdown elements with terminal coloring for premium look."""
    lines = text.split('\n')
    in_code_block = False
    
    for line in lines:
        # Code block handler
        if line.strip().startswith('```'):
            in_code_block = not in_code_block
            color = C_MAGENTA if in_code_block else C_RESET
            print(f"{color}  {"─" * 60}{C_RESET}")
            continue
            
        if in_code_block:
            print(f"{C_MAGENTA}  │ {line}{C_RESET}")
            continue
            
        # Headers
        if line.startswith('# '):
            print(f"\n{C_CYAN}{C_BOLD}{line[2:].upper()}{C_RESET}")
            print(f"{C_CYAN}{'═' * len(line)}{C_RESET}")
        elif line.startswith('## '):
            print(f"\n{C_BLUE}{C_BOLD}{line[3:]}{C_RESET}")
            print(f"{C_BLUE}{'─' * len(line)}{C_RESET}")
        elif line.startswith('### '):
            print(f"\n{C_GREEN}{C_BOLD}{line[4:]}{C_RESET}")
        # Bullet lists
        elif line.startswith('- ') or line.startswith('* '):
            print(f"  {C_YELLOW}•{C_RESET} {line[2:]}")
        # Number lists
        elif line.strip() and line.split('.')[0].isdigit() and line.strip().startswith(line.split('.')[0] + '.'):
            parts = line.split('.', 1)
            print(f"  {C_YELLOW}{parts[0]}.{C_RESET}{parts[1]}")
        # Metadata / URLs
        elif "URL:" in line or "http" in line:
            # Highlight URLs
            words = line.split(" ")
            highlighted = []
            for w in words:
                if w.startswith("http"):
                    highlighted.append(f"{C_BLUE}{w}{C_RESET}")
                else:
                    highlighted.append(w)
            print(" ".join(highlighted))
        else:
            print(line)

def handle_info(args):
    """Handles the 'info' command by listing available tools."""
    print(f"\n{C_YELLOW}Fetching tool schemas from Trailhead MCP server...{C_RESET}")
    res = call_mcp_tool("tools/list", {})
    
    if "error" in res:
        print(f"{C_RED}Error listing tools: {res['error']['message']}{C_RESET}")
        sys.exit(1)
        
    tools = res.get("result", {}).get("tools", [])
    print(f"\n{C_GREEN}Found {len(tools)} registered tools:{C_RESET}\n")
    
    for tool in tools:
        name = tool.get("name")
        desc = tool.get("description", "").split("\n")[0]
        schema = tool.get("inputSchema", {})
        props = schema.get("properties", {})
        
        print(f"🛠  {C_CYAN}{name}{C_RESET}")
        print(f"   {C_DIM}{desc}{C_RESET}")
        print(f"   {C_BOLD}Parameters:{C_RESET}")
        for p_name, p_val in props.items():
            req_star = f"{C_RED}*{C_RESET}" if p_name in schema.get("required", []) else ""
            p_desc = p_val.get("description", "").split("\n")[0]
            print(f"     - {C_GREEN}{p_name}{req_star}{C_RESET} ({p_val.get('type')}): {p_desc}")
        print("-" * 70)

def handle_search(args):
    """Handles the 'search' command."""
    params = {"query": args.query}
    if args.first:
        params["first"] = args.first
    if args.role:
        params["roles"] = [args.role]
    if args.level:
        params["levels"] = [args.level]
    if args.types:
        params["types"] = args.types
    if args.locale:
        params["locale"] = args.locale
        
    print(f"\n{C_YELLOW}Searching Trailhead index for \"{args.query}\"...{C_RESET}")
    res = call_mcp_tool("tools/call", {"name": "content_search", "arguments": params})
    
    if "error" in res:
        print(f"{C_RED}Error: {res['error']['message']}{C_RESET}")
        sys.exit(1)
        
    content_list = res.get("result", {}).get("content", [])
    if not content_list:
        print(f"{C_RED}No content or results returned.{C_RESET}")
        return
        
    structured = res.get("result", {}).get("structuredContent", {})
    results = structured.get("results", [])
    
    if not results:
        # Fall back to text response if structuredContent not present
        print(f"\n{C_GREEN}Search Result:{C_RESET}")
        for item in content_list:
            print(item.get("text"))
        return
        
    print(f"\n{C_GREEN}Found {len(results)} matches for \"{args.query}\":{C_RESET}\n")
    
    for idx, item in enumerate(results, 1):
        c_type = item.get("type", "UNKNOWN")
        emoji = TYPE_EMOJIS.get(c_type.upper(), "🎒")
        title = item.get("title", "No Title")
        api_name = item.get("apiName", "")
        points = item.get("pointTotal", 0)
        minutes = item.get("minuteTotal", 0)
        url = item.get("url", "")
        desc = item.get("description", "")
        
        print(f"{C_BOLD}[{idx}] {emoji} {title} ({c_type}){C_RESET}")
        print(f"    {C_CYAN}API Name (slug):{C_RESET}  {C_BOLD}{api_name}{C_RESET}")
        if points or minutes:
            print(f"    {C_YELLOW}Metrics:{C_RESET}          {points} points · {minutes} mins")
        print(f"    {C_BLUE}Link:{C_RESET}             {url}")
        if desc:
            print(f"    {C_DIM}Description:{C_RESET}      {desc}")
        print("-" * 80)

def handle_fetch(args):
    """Handles the 'fetch' command."""
    params = {"apiName": args.api_name}
    if args.expand:
        params["expand"] = True
        
    print(f"\n{C_YELLOW}Retrieving content for \"{args.name_or_slug}\" (apiName: {args.api_name})...{C_RESET}")
    res = call_mcp_tool("tools/call", {"name": "fetch_content", "arguments": params})
    
    if "error" in res:
        print(f"{C_RED}Error: {res['error']['message']}{C_RESET}")
        sys.exit(1)
        
    structured = res.get("result", {}).get("structuredContent", {})
    markdown_content = structured.get("markdown")
    
    if markdown_content:
        # We got the full markdown content from structured content!
        title = structured.get("title", args.name_or_slug)
        c_type = structured.get("type", "MODULE")
        url = structured.get("url", "")
        points = structured.get("pointTotal", 0)
        minutes = structured.get("minuteTotal", 0)
        
        print(f"\n{C_CYAN}{C_BOLD}{title.upper()} ({c_type}){C_RESET}")
        if points or minutes:
            print(f"{C_YELLOW}Metrics:{C_RESET} {points} Points · ~{minutes} min")
        if url:
            print(f"{C_BLUE}URL:{C_RESET} {url}")
        print("=" * 80)
        render_markdown(markdown_content)
    else:
        # Fall back to printing whatever text is returned in content (e.g., child lists for trails)
        content_list = res.get("result", {}).get("content", [])
        for item in content_list:
            text = item.get("text", "")
            render_markdown(text)

def main():
    print_banner()
    
    parser = argparse.ArgumentParser(
        description="Interact with the Salesforce Trailhead MCP server directly from your terminal.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    subparsers = parser.add_subparsers(title="commands", dest="command", required=True)
    
    # 'info' command
    subparsers.add_parser(
        "info",
        help="Query the Trailhead MCP server metadata and schemas for all exposed tools"
    )
    
    # 'search' command
    search_parser = subparsers.add_parser(
        "search",
        help="Search the Trailhead learning catalog for modules, trails, and badges"
    )
    search_parser.add_argument(
        "query",
        type=str,
        help="Search query terms (e.g., 'Agentforce', 'Apex Triggers')"
    )
    search_parser.add_argument(
        "--first",
        type=int,
        default=6,
        help="Number of search results to return"
    )
    search_parser.add_argument(
        "--role",
        type=str,
        choices=[
            "Administrator", "Architect", "Business Analyst", "Consultant",
            "Customer Service Professional", "Cybersecurity", "Data Analyst",
            "Designer", "Developer", "End User", "Marketer", "Sales Professional"
        ],
        help="Filter search results by role"
    )
    search_parser.add_argument(
        "--level",
        type=str,
        choices=["Foundational", "Intermediate", "Advanced"],
        help="Filter search results by difficulty level"
    )
    search_parser.add_argument(
        "--types",
        type=str,
        nargs="+",
        choices=["MODULE", "PROJECT", "TRAIL", "TRAILMIX", "SUPERBADGE", "BADGE", "TRAILHEAD_JOURNEY"],
        help="Filter search results by content type"
    )
    search_parser.add_argument(
        "--locale",
        type=str,
        default="en-US",
        help="Query locale context (e.g., 'en-US', 'de-DE', 'ja-JP')"
    )
    
    # 'fetch' command
    fetch_parser = subparsers.add_parser(
        "fetch",
        help="Retrieve full learning materials and markdown content for a specific badge/trail"
    )
    # Support both name_or_slug (positional) and --api-name (for backwards compatibility/clarity)
    fetch_parser.add_argument(
        "name_or_slug",
        type=str,
        help="The title or API name slug of the content to fetch (e.g. 'slack-first-service')"
    )
    fetch_parser.add_argument(
        "--api-name",
        type=str,
        help="Explicit apiName if different from name_or_slug argument"
    )
    fetch_parser.add_argument(
        "--expand",
        action="store_true",
        help="Expand the trail to retrieve complete children module content at once"
    )
    
    if len(sys.argv) == 1:
        parser.print_help()
        sys.exit(0)
        
    args = parser.parse_args()
    
    if args.command == "info":
        handle_info(args)
    elif args.command == "search":
        handle_search(args)
    elif args.command == "fetch":
        # If --api-name is not explicitly set, use the positional name_or_slug argument
        if not args.api_name:
            args.api_name = args.name_or_slug
        handle_fetch(args)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{C_RED}Operation cancelled by user.{C_RESET}")
        sys.exit(0)
