from pydantic import BaseModel
from agents import Agent, Runner,WebSearchTool
from dotenv import load_dotenv
import asyncio
load_dotenv(override=True)
from agents.model_settings import ModelSettings

INSTRUCTIONS = (
    "You are a research assistant. Given a search term, you search the web for that term and "
    "produce a concise summary of the results. The summary must 2-3 paragraphs and less than 300 "
    "words. Capture the main points. Write succinctly, no need to have complete sentences or good "
    "grammar. This will be consumed by someone synthesizing a report, so its vital you capture the "
    "essence and ignore any fluff. Do not include any additional commentary other than the summary "
    "itself."
)

search_agent = Agent(
    name="Search agent",
    instructions=INSTRUCTIONS,
    tools=[WebSearchTool()],
    model_settings=ModelSettings(tool_choice="required"),
)

async def main():
    query = "MCP（模型上下文協定）這項技術是什麼？有什麼應用？"
    search_agent_res = await Runner.run(search_agent, query)
    print(search_agent_res.final_output)

if __name__ == "__main__":
    asyncio.run(main())