from rich.markdown import Markdown
import os
import time
import asyncio
from rich.markdown import Markdown
from pydantic import BaseModel
from agents import Agent, Runner   # 假設你已安裝 openai-agents SDK
from planner_agent import planner_agent, WebSearchPlan, WebSearchItem
from search_agent import search_agent
from writer_agent import writer_agent, ReportData
from dotenv import load_dotenv
load_dotenv(override=True)

class ResearchManager:
    def __init__(self):
        print("Initialization complete. Please ensure that relevant models can be invoked successfully before use.")

    async def run(self, query: str) -> None:
        # Indicate that the research process is starting
        print("Starting research...")

        # Step 1: Generate search plan using planner_agent
        search_plan = await self._plan_searches(query)
        # Step 2: Perform the searches using search_agent
        search_results = await self._perform_searches(search_plan)
        # Step 3: Write the final report using writer_agent
        report = await self._write_report(query, search_results)

        # Final printed report
        print("\n\n=====REPORT=====\n\n")
        print(Markdown(report.markdown_report))
        print("\n\n=====FOLLOW UP QUESTIONS=====\n\n")
        follow_up_questions = "\n".join(report.follow_up_questions)
        print(Markdown(follow_up_questions))
    
        # Save as Markdown file
        self.save_report_as_md(query, report.markdown_report)
        
    async def _plan_searches(self, query: str) -> WebSearchPlan:
        print("Planning searches...")
        result = await Runner.run(
            planner_agent,
            f"Query: {query}",
        )
        return result.final_output_as(WebSearchPlan)
    
    async def _perform_searches(self, search_plan: WebSearchPlan) -> list[str]:
        """並行執行多個搜尋任務"""
        print("start searching...")
        num_completed = 0

        # 建立任務清單（使用 asyncio 並行處理）
        tasks = [asyncio.create_task(self._search(item)) for item in search_plan.searches]
        results = []

        for task in asyncio.as_completed(tasks):
            result = await task
            if result is not None:
                results.append(result)
            num_completed += 1
            print(f"Search progress: {num_completed}/{len(tasks)} completed")
        return results
    
    async def _search(self, item: WebSearchItem) -> str | None:
        print(f"Search term: {item.query}\nReason for searching: {item.reason}")
        try:
            result = await Runner.run(
                search_agent,
                input=f"Search term: {item.query}\nReason for searching: {item.reason}"
            )
            return str(result.final_output)
        except Exception:
            return None
        
    async def _write_report(self, query: str, search_results: list[str]) -> ReportData:
        """呼叫 Writer Agent，整合搜尋結果並生成研究報告"""
        print("Thinking about report...")
        print(f"Original query: {query}\nSummarized search results: {search_results}")

        result = await Runner.run(
            writer_agent,
            input=f"Original query: {query}\nSummarized search results: {search_results}",
        )

        return result.final_output_as(ReportData)
    
    def save_report_as_md(self, query: str, markdown_content: str) -> None:
        """將研究報告儲存為 Markdown 文件"""
        folder_name = "research_reports"
        if not os.path.exists(folder_name):
            os.makedirs(folder_name)

        # 用查詢內容當檔名（移除不合法字元）
        sanitized_query = query.replace(" ", "_").replace("：", "").replace("?", "")
        file_name = f"{folder_name}/Research_Report_on_{sanitized_query}.md"

        with open(file_name, "w", encoding="utf-8") as file:
            file.write(markdown_content)

        print(f"Research report saved: {file_name}")

async def main():
    research_manager = ResearchManager()
    query = "我想深入了解MCP（模型上下文協定）這項技術。"
    await research_manager.run(query)

if __name__ == "__main__":
    asyncio.run(main())

    

    

    

