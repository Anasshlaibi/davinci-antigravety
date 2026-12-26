"""Exercise the same MCP transport as a client. One JSON tool invocation on stdin."""
import asyncio,json,sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import base64

async def main():
    request=json.load(sys.stdin)
    params=StdioServerParameters(command=sys.executable,args=[str(Path(__file__).with_name("creative_mcp.py"))])
    async with stdio_client(params) as pair, ClientSession(*pair) as client:
        await client.initialize()
        if not request:
            print([t.name for t in (await client.list_tools()).tools])
            return
        result=await client.call_tool(request["tool"],request["args"])
        for item in result.content:
            if item.type=="image":
                Path("mcp-review.jpg").write_bytes(base64.b64decode(item.data))
            elif item.type=="text":
                print(item.text)
        if result.isError:
            raise RuntimeError("MCP failed")

if __name__=="__main__":
    asyncio.run(main())
