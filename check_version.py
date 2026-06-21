from pydantic_ai import Agent
from pydantic_ai.providers.groq import GroqProvider
from pydantic_ai.models.groq import GroqModel
import asyncio, os
from dotenv import load_dotenv
load_dotenv()

async def main():
    model = GroqModel("llama-3.3-70b-versatile", provider=GroqProvider(api_key=os.getenv("GROQ_API_KEY")))
    agent = Agent(model=model, system_prompt="Trả lời ngắn gọn.")
    result = await agent.run("Xin chào")
    print("Type:", type(result))
    print("Attrs:", [a for a in dir(result) if not a.startswith('_')])

asyncio.run(main())
