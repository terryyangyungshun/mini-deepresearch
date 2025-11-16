from pydantic import BaseModel
from agents import Agent, Runner
from dotenv import load_dotenv
import asyncio
load_dotenv(override=True)

PROMPT = (
    "You are a helpful research assistant. Given a query, come up with a set of web searches "
    "to perform to best answer the query. Output between 5 and 10 terms to query for."
    "respond in zh-TW."
)


class WebSearchItem(BaseModel):
    reason: str
    "Your reasoning for why this search is important to the query."

    query: str
    "The search term to use for the web search."


class WebSearchPlan(BaseModel):
    searches: list[WebSearchItem]
    """A list of web searches to perform to best answer the query."""


planner_agent = Agent(
    name="PlannerAgent",
    instructions=PROMPT,
    model="o4-mini",
    output_type=WebSearchPlan,
)

async def main():
    query = "我想深入了解MCP（模型上下文協定）這項技術。"
    planner_agent_res = await Runner.run(planner_agent, query)
    print(planner_agent_res.final_output)

if __name__ == "__main__":
    asyncio.run(main())